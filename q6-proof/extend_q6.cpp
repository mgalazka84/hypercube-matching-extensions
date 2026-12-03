// Construct a Hamilton cycle of Q6 through a supplied matching.
// Compile with c++ -std=c++17 -O3 extend_q6.cpp -o extend_q6
// Give one edge "u v" per input line, labels 0..63; blank lines and # comments
// are accepted. The output lists 64 vertices; the last is adjacent to the first.
// Run ./extend_q6 --self-test for reproducible examples and regression checks.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <random>
#include <sstream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

using Mask = std::uint64_t;
constexpr int order = 64;
using Order = std::array<int, order>;
using Matching = std::array<int, order>;

Mask bit(int v) { return Mask{1} << v; }
bool neighbors(int a, int b) {
    const unsigned d = static_cast<unsigned>(a ^ b);
    return d && (d & (d - 1)) == 0;
}
int first(Mask s) { return __builtin_ctzll(s); }
int count(Mask s) { return __builtin_popcountll(s); }

Matching empty_matching() { Matching m; m.fill(-1); return m; }
void add(Matching& m, int a, int b) {
    if (a < 0 || a >= order || b < 0 || b >= order || !neighbors(a,b))
        throw std::invalid_argument("endpoints must be adjacent vertices in 0..63");
    if (m[a] != -1 || m[b] != -1)
        throw std::invalid_argument("an endpoint already belongs to a matching edge");
    m[a] = b; m[b] = a;
}

Matching parse(std::istream& input) {
    Matching m = empty_matching();
    std::string line;
    unsigned line_number = 0;
    while (std::getline(input, line)) {
        ++line_number;
        const auto comment = line.find('#');
        if (comment != std::string::npos) line.erase(comment);
        std::istringstream words(line);
        words >> std::ws;
        if (words.eof()) continue;
        int a, b;
        std::string extra;
        try {
            if (!(words >> a >> b) || (words >> extra))
                throw std::invalid_argument("expected exactly two decimal vertex labels");
            add(m, a, b);
        } catch (const std::invalid_argument& e) {
            throw std::invalid_argument("line " + std::to_string(line_number) + ": " + e.what());
        }
    }
    if (input.bad()) throw std::runtime_error("input could not be read");
    return m;
}

// The checker uses only the supplied matching and the resulting cyclic order.
bool valid(const Matching& m, const Order& cycle) {
    Mask seen = 0;
    for (int v : cycle) {
        if (v < 0 || v >= order || (seen & bit(v))) return false;
        seen |= bit(v);
    }
    for (int i = 0; i < order; ++i) {
        const int a = cycle[i], before = cycle[(i + order - 1) % order],
                  after = cycle[(i + 1) % order];
        if (!neighbors(a, after) ||
            (m[a] >= 0 && m[a] != before && m[a] != after)) return false;
    }
    return true;
}

class Extension {
    const Matching& m;
    std::array<Mask, order> adj{};
    std::array<int, order> priority{};
    Order path{};
    unsigned budget = 0;
    bool limited = false;

    bool visit(int last, Mask unused, int length) {
        if (limited) {
            if (budget == 0) return false;
            --budget;
        }
        if (!unused) return neighbors(last, path[0]);
        Mask next = adj[last] & unused;
        if (!next || !(adj[path[0]] & unused)) return false;
        const Mask possible = unused | bit(last) | bit(path[0]);

        // Each unvisited singleton needs two neighbors. Each endpoint of a
        // prescribed two-vertex block needs one neighbor outside that block.
        // If a remaining vertex needs every available neighbor, the current
        // end must go directly to it when the two are adjacent.
        for (Mask vertices = unused; vertices; vertices &= vertices - 1) {
            const int v = first(vertices);
            const int need = m[v] < 0 ? 2 : 1;
            Mask usable = adj[v] & possible;
            if (m[v] >= 0) usable &= ~bit(m[v]);
            const int degree = count(usable);
            if (degree < need) return false;
            if (degree == need && last != path[0] && (usable & bit(last)))
                next &= bit(v);
        }
        if (!next) return false;

        // Prefer leaving the next block through a vertex with few options.
        // The ordering affects speed only. The last pass has no node budget.
        struct Choice { int entrance, score; };
        std::array<Choice, 6> choices{};
        int nchoices = 0;
        for (; next; next &= next - 1) {
            int v = first(next), w = m[v] < 0 ? v : m[v];
            Mask remaining = unused & ~bit(v) & ~bit(w);
            choices[nchoices++] = {v, order * count(adj[w] & remaining) + priority[v]};
        }
        // Insertion sort is enough for the at most six neighbors of a cube vertex.
        for (int i = 1; i < nchoices; ++i) {
            const Choice item = choices[i];
            int j = i;
            while (j > 0 && choices[j-1].score > item.score) {
                choices[j] = choices[j-1];
                --j;
            }
            choices[j] = item;
        }
        for (int i = 0; i < nchoices; ++i) {
            const int v = choices[i].entrance, w = m[v];
            path[length] = v;
            Mask remaining = unused & ~bit(v);
            if (w >= 0) {
                path[length+1] = w;
                if (visit(w, remaining & ~bit(w), length+2)) return true;
            } else if (visit(v, remaining, length+1)) return true;
        }
        return false;
    }

public:
    explicit Extension(const Matching& matching) : m(matching) {
        for (int v = 0; v < order; ++v)
            for (int j = 0; j < 6; ++j) adj[v] |= bit(v ^ (1 << j));
    }
    Order run() {
        path[0] = 0;
        int last = 0, length = 1;
        Mask unused = ~bit(0);
        // A cycle can be rotated to start at zero and reversed to follow
        // its prescribed edge first if it has one.
        if (m[0] >= 0) {
            last = m[0]; path[length++] = last; unused &= ~bit(last);
        }
        std::mt19937 rng(624563);
        std::iota(priority.begin(), priority.end(), 0);
        for (int pass = 0; pass <= 6; ++pass) {
            if (pass) std::shuffle(priority.begin(), priority.end(), rng);
            limited = pass < 6;
            budget = 2048;
            if (visit(last, unused, length)) {
                if (!valid(m, path)) throw std::logic_error("cycle validation failed");
                return path;
            }
        }
        throw std::runtime_error("complete search found no extending cycle");
    }
};

void self_test() {
    Matching empty = empty_matching();
    (void)Extension(empty).run();
    Matching perfect = empty;
    for (int v = 0; v < order; v += 2) add(perfect, v, v+1);
    (void)Extension(perfect).run();
    // A maximal matching with six holes and 5,6,5,5,4,4 edges per direction.
    const std::pair<int,int> example[] = {
        {0,4},{1,3},{2,6},{5,13},{7,15},{8,24},{9,25},{10,11},{12,28},
        {16,48},{17,49},{18,19},{20,52},{21,29},{22,23},{26,27},{30,62},
        {32,36},{33,41},{34,42},{35,51},{37,39},{44,46},{45,47},{50,54},
        {53,55},{56,60},{58,59},{61,63}
    };
    Matching difficult = empty;
    for (const auto& edge : example) add(difficult,edge.first,edge.second);
    (void)Extension(difficult).run();
    std::vector<std::pair<int,int>> edges;
    for (int v = 0; v < order; ++v)
        for (int j = 0; j < 6; ++j) if (v < (v^(1<<j))) edges.emplace_back(v,v^(1<<j));
    std::mt19937 rng(625411);
    for (int trial = 0; trial < 1000; ++trial) {
        std::shuffle(edges.begin(), edges.end(), rng);
        Matching m = empty;
        // Every other run completes the random greedy matching to maximality.
        size_t limit = trial % 2 == 0 ? edges.size() : rng() % (edges.size()+1);
        for (size_t i = 0; i < limit; ++i) {
            auto [u,v] = edges[i];
            if (m[u] == -1 && m[v] == -1) add(m,u,v);
        }
        (void)Extension(m).run();
    }
    std::cout << "Verified an empty, a perfect, a specified 29-edge, and 1000 random matchings.\n";
}

int main(int argc, char** argv) {
    try {
        if (argc == 2 && std::string(argv[1]) == "--self-test") { self_test(); return 0; }
        if (argc == 2 && std::string(argv[1]) == "--help") {
            std::cout << "Read matching edges (decimal u v) from standard input. "
                         "Output one cyclic order of all 64 vertex labels.\n";
            return 0;
        }
        if (argc != 1) throw std::invalid_argument("expected no arguments, --self-test or --help");
        const auto m = parse(std::cin);
        const auto tour = Extension(m).run();
        for (int i = 0; i < order; ++i) std::cout << (i ? " " : "") << tour[i];
        std::cout << '\n';
        return 0;
    } catch (const std::exception& e) {
        std::cerr << "extend_q6: " << e.what() << '\n';
        return 1;
    }
}

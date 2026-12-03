// Computational certificate for Hamiltonian extension in the six-cube.
// C++17. Usage: verify_interface <required-port mask in hex> <extra-port mask in hex>
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdlib>
#include <exception>
#include <iomanip>
#include <iostream>
#include <limits>
#include <numeric>
#include <stdexcept>
#include <string>
#include <vector>

using Mask = std::uint32_t;
using Count = std::uint64_t;
constexpr int vertices = 32;
constexpr int dimensions = 5;
constexpr int max_ports = 8;
constexpr Mask all_vertices = std::numeric_limits<Mask>::max();
using Pairing = std::array<int, max_ports>;
using CubeMap = std::array<int, vertices>;
using Ordering = std::array<int, vertices>;

void require(bool ok, const char* message) {
    if (!ok) throw std::runtime_error(message);
}
Mask bit(int v) { return Mask(1) << v; }
int low_vertex(Mask nonempty) { return __builtin_ctz(nonempty); }
int size_of(Mask set) { return __builtin_popcount(set); }
int parity(int v) { return __builtin_parity(static_cast<unsigned>(v)); }

Mask parse_mask(const char* input) {
    std::string text(input);
    std::size_t end;
    const auto value = std::stoull(text, &end, 16);
    require(end == text.size() && value <= all_vertices, "invalid port mask");
    return static_cast<Mask>(value);
}

struct Symmetry { CubeMap forward, inverse; };

class InterfaceSearch {
public:
    InterfaceSearch(Mask required, Mask extra, bool emit)
        : required_(required), extra_(extra), ports_(required | extra), emit_(emit) {
        require((required & extra) == 0, "required and optional ports overlap");
        require(required && size_of(required) <= 4 && size_of(ports_) <= max_ports,
                "unexpected number of ports");
        mate_.fill(-1);
        port_index_.fill(-1);
        Mask color[2]{};
        for (int v = 0; v < vertices; ++v) {
            for (int j = 0; j < dimensions; ++j) neighbors_[v] |= bit(v ^ (1 << j));
            color[parity(v)] |= bit(v);
            if (ports_ & bit(v)) {
                port_index_[v] = num_ports_;
                port_label_[num_ports_++] = v;
            }
        }
        require(size_of(ports_ & color[0]) == size_of(ports_ & color[1]), "unbalanced port set");
        require(!(extra & color[0]) || !(extra & color[1]), "optional ports have different parities");
        list_symmetries();
        Pairing empty;
        empty.fill(-1);
        list_pairings(empty);
        for (const auto& observed : pairings_) {
            std::vector<std::size_t> usable;
            for (std::size_t i = 0; i < pairings_.size(); ++i)
                if (connected(observed, pairings_[i])) usable.push_back(i);
            compatible_.push_back(std::move(usable));
        }
    }

    void run() {
        if (emit_) {
            std::cout.write("Q6P1", 4);
            for (const Mask value : {required_, extra_})
                for (int j = 0; j < 4; ++j) std::cout.put(static_cast<char>((value >> (8 * j)) & 255));
        }
        enumerate_matchings(~required_, 0);
        if (emit_) {
            std::cout.put('Z');
            std::cout.flush();
            require(std::cout.good(), "could not finish the certificate stream");
        }
        auto& report = emit_ ? std::cerr : std::cout;
        report << std::hex << std::setfill('0') << std::setw(8) << required_ << ','
                  << std::setw(8) << extra_ << std::dec << ',' << symmetries_.size()
                  << ',' << pairings_.size() << ',' << maximal_ << ',' << canonical_
                  << ',' << witnesses_ << '\n';
    }

private:
    Mask required_, extra_, ports_;
    bool emit_;
    int num_ports_ = 0;
    std::array<Mask,vertices> neighbors_{};
    CubeMap mate_, port_index_;
    std::array<int,max_ports> port_label_{};
    std::vector<Symmetry> symmetries_;
    std::vector<Pairing> pairings_;
    std::vector<std::vector<std::size_t>> compatible_;
    Count maximal_ = 0, canonical_ = 0, witnesses_ = 0;

    // Retain every translation/coordinate permutation preserving S and R separately.
    void list_symmetries() {
        std::array<int,dimensions> permutation;
        std::iota(permutation.begin(), permutation.end(), 0);
        do {
            for (int t = 0; t < vertices; ++t) {
                Symmetry f;
                Mask required_image = 0, extra_image = 0;
                for (int v = 0; v < vertices; ++v) {
                    int w = t;
                    for (int j = 0; j < dimensions; ++j)
                        if (v & (1 << j)) w ^= 1 << permutation[j];
                    f.forward[v] = w;
                    f.inverse[w] = v;
                    if (required_ & bit(v)) required_image |= bit(w);
                    if (extra_ & bit(v)) extra_image |= bit(w);
                }
                if (required_image == required_ && extra_image == extra_) symmetries_.push_back(f);
            }
        } while (std::next_permutation(permutation.begin(), permutation.end()));
        require(!symmetries_.empty(), "missing identity symmetry");
    }

    bool canonical_matching() const {
        for (const auto& f : symmetries_) {
            for (int v = 0; v < vertices; ++v) {
                const int before = mate_[f.inverse[v]];
                const int image = before < 0 ? vertices : f.forward[before];
                const int original = mate_[v] < 0 ? vertices : mate_[v];
                if (image < original) return false;
                if (image > original) break;
            }
        }
        return true;
    }

    // Vertices labelled forced have a previously skipped neighbor. Each must
    // be matched before it can leave remaining, ensuring independent holes.
    void enumerate_matchings(Mask remaining, Mask forced) {
        if (!remaining) {
            ++maximal_;
            if (canonical_matching()) {
                ++canonical_;
                if (emit_) {
                    std::cout.put('M');
                    for (int value : mate_) std::cout.put(static_cast<char>(value < 0 ? 255 : value));
                }
                check_interfaces();
                if (emit_) std::cout.put('E');
            }
            return;
        }
        Mask candidates = forced ? forced : remaining;
        int choice = -1, fewest = vertices + 1;
        while (candidates) {
            const int v = low_vertex(candidates);
            candidates &= candidates - 1;
            const int degree = size_of(remaining & neighbors_[v]);
            if (degree < fewest) {
                fewest = degree;
                choice = v;
                if (!degree) break;
            }
        }
        const bool must_match = forced & bit(choice);
        remaining &= ~bit(choice);
        forced &= remaining;
        Mask possible = neighbors_[choice] & remaining;
        if (!must_match) enumerate_matchings(remaining, forced | possible);
        for (; possible; possible &= possible - 1) {
            const int other = low_vertex(possible);
            mate_[choice] = other;
            mate_[other] = choice;
            enumerate_matchings(remaining & ~bit(other), forced & ~bit(other));
            mate_[choice] = mate_[other] = -1;
        }
    }

    void list_pairings(Pairing partial) {
        int a = 0;
        while (a < num_ports_ && partial[a] >= 0) ++a;
        if (a == num_ports_) {
            pairings_.push_back(partial);
            return;
        }
        for (int b = a + 1; b < num_ports_; ++b) {
            if (partial[b] >= 0) continue;
            partial[a] = b;
            partial[b] = a;
            list_pairings(partial);
            partial[b] = -1;
        }
    }

    // Contracting either matching gives a cycle precisely when the alternating
    // traversal of the two matchings visits all port labels (two per step).
    bool connected(const Pairing& p, const Pairing& q) const {
        int position = 0, steps = 0;
        do {
            position = q[p[position]];
            ++steps;
        } while (position != 0);
        return 2 * steps == num_ports_;
    }

    struct Chain { int length = 0; Mask mask = 0; std::array<int,4> order{}; };
    struct PathBlocks {
        std::array<Chain,vertices> chains{};
        Mask endpoints = 0;
    };

    // The union of the internal and virtual matchings is a disjoint union of
    // paths with at most four vertices. Internal edges avoid required ports;
    // optional ports have the same parity and cannot be adjacent in the cube.
    PathBlocks build_blocks(const Pairing& auxiliary) const {
        std::array<std::array<int,2>,vertices> adjacency{};
        std::array<int,vertices> degree{};
        auto join = [&](int a, int b) {
            require(degree[a] < 2 && degree[b] < 2, "forced degree exceeds two");
            adjacency[a][degree[a]++] = b;
            adjacency[b][degree[b]++] = a;
        };
        for (int v = 0; v < vertices; ++v)
            if (v < mate_[v]) join(v, mate_[v]);
        for (int i = 0; i < num_ports_; ++i)
            if (i < auxiliary[i]) join(port_label_[i], port_label_[auxiliary[i]]);

        PathBlocks blocks;
        Mask covered = 0;
        for (int v = 0; v < vertices; ++v) {
            if (degree[v] == 2) continue;
            Chain& path = blocks.chains[v];
            blocks.endpoints |= bit(v);
            int previous = -1, current = v;
            while (true) {
                require(path.length < 4, "forced chain exceeds four vertices");
                path.order[path.length++] = current;
                path.mask |= bit(current);
                int next = -1;
                for (int j = 0; j < degree[current]; ++j)
                    if (adjacency[current][j] != previous) next = adjacency[current][j];
                if (next < 0) break;
                previous = current;
                current = next;
            }
            covered |= path.mask;
        }
        require(covered == all_vertices, "closed component in forced edges");
        return blocks;
    }

    bool add_blocks(const PathBlocks& blocks, Ordering& cycle, int root,
                    int last, int used, Mask remaining) const {
        if (!remaining) return (neighbors_[last] & bit(root)) != 0;
        Mask choices = neighbors_[last] & blocks.endpoints & remaining;
        for (; choices; choices &= choices - 1) {
            const Chain& path = blocks.chains[low_vertex(choices)];
            const int next_last = path.order[path.length - 1];
            if (add_blocks(blocks, cycle, root, next_last, used + path.length, remaining ^ path.mask)) {
                std::copy_n(path.order.begin(), path.length, cycle.begin() + used);
                return true;
            }
        }
        return false;
    }

    bool find_cycle(const Pairing& auxiliary, Ordering& cycle) const {
        const auto blocks = build_blocks(auxiliary);
        const int root = low_vertex(blocks.endpoints);
        const auto& first = blocks.chains[root];
        std::copy_n(first.order.begin(), first.length, cycle.begin());
        return add_blocks(blocks, cycle, root, first.order[first.length - 1],
                          first.length, ~first.mask);
    }

    // Validate the reported cyclic order directly against the two prescribed
    // matchings and recover the actual ends after cutting all virtual edges.
    Pairing verify_witness(const Ordering& cycle, const Pairing& auxiliary) const {
        Pairing observed;
        observed.fill(-1);
        Mask seen = 0;
        int last_end = -1, first_end = -1, removed = 0;
        for (int i = 0; i < vertices; ++i) {
            const int v = cycle[i], u = cycle[(i + 1) % vertices];
            const int prev = cycle[(i + vertices - 1) % vertices];
            require(v >= 0 && v < vertices && !(seen & bit(v)), "invalid vertex in Hamilton order");
            seen |= bit(v);
            require(mate_[v] < 0 || mate_[v] == u || mate_[v] == prev, "missing internal edge");
            const int a = port_index_[v], b = port_index_[u];
            const bool cut = a >= 0 && b >= 0 && auxiliary[a] == b;
            require(cut || (neighbors_[v] & bit(u)), "unexpected noncube edge");
            if (a >= 0) require(cut || auxiliary[a] == port_index_[prev], "missing auxiliary edge");
            if (cut) {
                ++removed;
                if (last_end < 0) first_end = a;
                else {
                    observed[last_end] = a;
                    observed[a] = last_end;
                }
                last_end = b;
            }
        }
        require(seen == all_vertices && removed * 2 == num_ports_, "invalid cuts");
        observed[first_end] = last_end;
        observed[last_end] = first_end;
        return observed;
    }

    void check_interfaces() {
        std::vector<bool> done(pairings_.size(), false);
        for (std::size_t i = 0; i < pairings_.size(); ++i) {
            if (done[i]) continue;
            Ordering cycle{};
            if (!find_cycle(pairings_[i], cycle)) {
                std::cerr << "Unresolved internal matching:";
                for (int z = 0; z < vertices; ++z) if (z < mate_[z])
                    std::cerr << ' ' << z << '-' << mate_[z];
                std::cerr << "\nAuxiliary pairing:";
                for (int j = 0; j < num_ports_; ++j) if (j < pairings_[i][j])
                    std::cerr << ' ' << port_label_[j] << '-' << port_label_[pairings_[i][j]];
                std::cerr << '\n';
                throw std::runtime_error("interface verification failed");
            }
            ++witnesses_;
            const Pairing q = verify_witness(cycle, pairings_[i]);
            if (emit_) {
                std::cout.put('C');
                Mask cuts = 0;
                for (int k = 0; k < vertices; ++k) {
                    const int a = port_index_[cycle[k]], b = port_index_[cycle[(k + 1) % vertices]];
                    if (a >= 0 && b >= 0 && pairings_[i][a] == b) cuts |= bit(k);
                }
                for (int j = 0; j < 4; ++j) std::cout.put(static_cast<char>((cuts >> (8 * j)) & 255));
                for (int value : cycle) std::cout.put(static_cast<char>(value));
            }
            const auto where = std::find(pairings_.begin(), pairings_.end(), q);
            require(where != pairings_.end(), "invalid endpoint pairing");
            const auto index = static_cast<std::size_t>(where - pairings_.begin());
            for (std::size_t j : compatible_[index]) done[j] = true;
            require(done[i], "witness has incompatible boundary");
        }
    }
};

int main(int argc, char** argv) {
    try {
        std::ios::sync_with_stdio(false);
        require(argc == 3 || (argc == 4 && std::string(argv[3]) == "--emit"),
                "usage: verify_interface MANDATORY_HEX OPTIONAL_HEX [--emit]");
        InterfaceSearch search(parse_mask(argv[1]), parse_mask(argv[2]), argc == 4);
        search.run();
        return EXIT_SUCCESS;
    } catch (const std::exception& failure) {
        std::cerr << failure.what() << '\n';
        return EXIT_FAILURE;
    }
}

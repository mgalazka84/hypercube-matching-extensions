// Verify path-cover witnesses for one specified interface in Q5. C++17.
// Usage: check_stream required_hex extra_hex census.txt < certificate.bin
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>

using Mask = std::uint32_t;
using Count = std::uint64_t;
using Mates = std::array<unsigned char, 32>;
using Boundary = std::array<unsigned char, 8>;
using Bits = std::array<Count, 2>;
constexpr unsigned char absent = 255;

void check(bool value, const char* message) {
    if (!value) throw std::runtime_error(message);
}
Mask bit(int vertex) { return Mask(1) << vertex; }
bool neighboring(int a, int b) {
    unsigned d = unsigned(a ^ b);
    return d && !(d & (d-1));
}
void read_exact(void* dst, std::size_t n) {
    check(std::fread(dst, 1, n, stdin) == n, "truncated stream");
}
Mask read_mask() {
    unsigned char b[4]; read_exact(b, 4);
    return Mask(b[0]) | (Mask(b[1]) << 8) | (Mask(b[2]) << 16) | (Mask(b[3]) << 24);
}
struct Transform { Mates f, inv; };

std::vector<Transform> stabilizer(Mask required, Mask extra) {
    // All automorphisms of a cube permute coordinates and flip coordinate bits.
    std::array<int,5> weights{1,2,4,8,16};
    std::vector<Transform> result;
    do {
        for (int origin=0; origin<32; ++origin) {
            Transform t{}; Mask s=0,r=0;
            for (int a=0;a<32;++a) {
                int v=origin;
                for (int i=0;i<5;++i) if (a & (1<<i)) v ^= weights[i];
                t.f[a]=v; t.inv[v]=a;
                if (required & bit(a)) s |= bit(v);
                if (extra & bit(a)) r |= bit(v);
            }
            if (s==required && r==extra) result.push_back(t);
        }
    } while (std::next_permutation(weights.begin(), weights.end()));
    return result;
}

class Boundaries {
public:
    explicit Boundaries(Mask terminals) {
        index.fill(absent);
        for (int v=0;v<32;++v) if (terminals & bit(v)) index[v]=n++;
        check(n>=2 && n<=8 && !(n%2), "bad terminal count");
        Boundary blank{}; blank.fill(absent);
        generate(blank);
        for (std::size_t j=0;j<pairs.size();++j) {
            all[j/64] |= Count(1)<<(j%64);
            Bits hits{};
            for (std::size_t k=0;k<pairs.size();++k) {
                // Reachability in the undirected union of two pairings.
                unsigned reached=1, frontier=1;
                while (frontier) {
                    int u=__builtin_ctz(frontier); frontier &= frontier-1;
                    unsigned out=(1u<<pairs[j][u]) | (1u<<pairs[k][u]);
                    frontier |= out & ~reached;
                    reached |= out;
                }
                if (reached == (1u<<n)-1) hits[k/64] |= Count(1)<<(k%64);
            }
            compatible.emplace(code(pairs[j]),hits);
        }
    }
    std::array<unsigned char,32> index;
    Bits all{};
    const Bits& accepts(const Boundary& q) const {
        auto it=compatible.find(code(q)); check(it!=compatible.end(),"invalid endpoint pairing");
        return it->second;
    }
private:
    int n=0;
    std::vector<Boundary> pairs;
    std::unordered_map<unsigned,Bits> compatible;
    unsigned code(const Boundary& b) const {
        unsigned value=0;
        for (int i=0;i<n;++i) value=(value<<3) | b[i];
        return value;
    }
    void generate(Boundary b) {
        int i=0; while (i<n && b[i]!=absent) ++i;
        if (i==n) {pairs.push_back(b); return;}
        check(i<8,"invalid pairing recursion");
        for (int j=i+1;j<n && j<8;++j) if (b[j]==absent) {
            b[i]=j; b[j]=i; generate(b); b[i]=b[j]=absent;
        }
    }
};

Bits inspect_cover(const Mates& m, Mask terminals, const Boundaries& boundaries) {
    Mask omitted=read_mask();
    Mates order; read_exact(order.data(),order.size());
    Mask visited=0, terminal_ends=0;
    for (unsigned char v:order) {
        check(v<32 && !(visited&bit(v)),"ordering is not a permutation");
        visited |= bit(v);
    }
    Boundary pairing{}; pairing.fill(absent);
    int first=-1;
    for (int i=0;i<32;++i) {
        int u=order[i], v=order[(i+1)%32], w=order[(i+31)%32];
        bool cut=omitted&bit(i), prev_cut=omitted&bit((i+31)%32);
        if (cut) {
            Mask ends=bit(u)|bit(v);
            check(!(terminal_ends&ends), "deleted edges share an endpoint");
            terminal_ends |= ends;
            if (first<0) first=i;
        } else check(neighboring(u,v), "noncube edge in a path");
        check(m[u]==absent || (!cut && m[u]==v) || (!prev_cut && m[u]==w),
              "prescribed cube edge missing from path cover");
    }
    check(terminal_ends==terminals && first>=0, "wrong boundary of path cover");
    // Read each ordinary path between successive cuts in cyclic order.
    int start=boundaries.index[order[(first+1)%32]];
    for (int step=1;step<=32;++step) {
        int i=(first+step)%32;
        if (!(omitted&bit(i))) continue;
        int end=boundaries.index[order[i]];
        check(start!=end, "singleton path");
        pairing[start]=end; pairing[end]=start;
        start=boundaries.index[order[(i+1)%32]];
    }
    return boundaries.accepts(pairing);
}

Count inspect_matching(const Mates& m, Mask required,
                       const std::vector<Transform>& group,
                       std::unordered_set<Count>& seen, unsigned& edges) {
    Count id=0; Mask holes=0;
    edges=0;
    for (int v=0;v<32;++v) {
        int w=m[v];
        if (w!=absent) {
            check(w<32 && neighboring(v,w) && m[w]==v && !(required&bit(v)),
                  "invalid internal matching");
            if (v<w) ++edges;
        } else if (!(required&bit(v))) holes |= bit(v);
        if (!__builtin_parity(unsigned(v))) {
            // The partners of the 16 even vertices uniquely encode this matching.
            int direction=(w==absent)?5:__builtin_ctz(unsigned(v^w));
            id=(id<<3)|direction;
        }
    }
    for (int v=0;v<32;++v) if (holes&bit(v))
        for (int j=0;j<5;++j) check(!(holes&bit(v^(1<<j))), "matching is not maximal");
    check(seen.insert(id).second, "duplicate matching record");
    unsigned fixed=0;
    for (const Transform& t:group) {
        bool equal=true;
        for (int v=0;v<32;++v) {
            int w=m[t.inv[v]];
            int image=w==absent?absent:t.f[w];
            if (image==m[v]) continue;
            check(image>m[v], "noncanonical matching");
            equal=false; break;
        }
        fixed+=equal;
    }
    check(fixed>0 && group.size()%fixed==0, "bad orbit size");
    return group.size()/fixed;
}

using Census=std::array<Count,17>;
Census read_census(const char* path, Mask required) {
    std::ifstream input(path);
    check(bool(input),"cannot open independent census");
    std::string line;
    while (std::getline(input,line)) {
        std::istringstream row(line); std::string key;
        if (!(row>>key) || std::stoul(key,nullptr,16)!=required) continue;
        Count total=0,sum=0; Census counts{};
        while (row>>key) {
            auto pos=key.find('=');
            check(pos!=std::string::npos,"bad census");
            auto field=key.substr(0,pos); auto value=std::stoull(key.substr(pos+1));
            if (field=="total") total=value;
            else {counts.at(std::stoul(field))=value; sum+=value;}
        }
        check(sum && total==sum,"invalid census totals");
        return counts;
    }
    throw std::runtime_error("required set absent in independent census");
}

int main(int argc,char** argv) {
    try {
        check(argc==4,"usage: check_stream REQUIRED_HEX EXTRA_HEX census.txt");
        std::setvbuf(stdin,nullptr,_IOFBF,1024*1024);
        char magic[4]; read_exact(magic,4); check(std::memcmp(magic,"Q6P1",4)==0,"wrong format");
        Mask required=read_mask(),extra=read_mask();
        check(required==std::stoul(argv[1],nullptr,16) && extra==std::stoul(argv[2],nullptr,16)
              && !(required&extra), "port masks mismatch");
        auto expected=read_census(argv[3],required);
        auto group=stabilizer(required,extra);
        Boundaries boundary(required|extra);
        std::unordered_set<Count> seen;
        Census actual{}; Count witnesses=0;
        int tag=std::fgetc(stdin);
        while (tag=='M') {
            Mates m; read_exact(m.data(),m.size()); unsigned k;
            Count multiplicity=inspect_matching(m,required,group,seen,k);
            actual.at(k)+=multiplicity;
            Bits covered{};
            while ((tag=std::fgetc(stdin))=='C') {
                auto hits=inspect_cover(m,required|extra,boundary);
                covered[0]|=hits[0]; covered[1]|=hits[1]; ++witnesses;
            }
            check(tag=='E' && covered==boundary.all,"missing pairing or end marker");
            tag=std::fgetc(stdin);
        }
        check(tag=='Z' && std::fgetc(stdin)==EOF && !std::ferror(stdin),"unexpected trailing state");
        check(actual==expected, "matching orbit totals do not match independent census");
        Count raw=0;for(auto n:actual)raw+=n;
        std::cout<<argv[1]<<','<<argv[2]<<','<<raw<<','<<seen.size()<<','<<witnesses<<'\n';
    } catch (const std::exception& e) {
        std::cerr<<e.what()<<'\n';return EXIT_FAILURE;
    }
}

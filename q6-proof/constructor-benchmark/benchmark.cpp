// Build beside extend_q6.cpp, or specify its directory with -I.
// Example: c++ -O3 -std=c++17 -I.. benchmark.cpp -o benchmark
// Run: ./benchmark ../example_matching.txt > local-benchmark.csv
#define main extend_q6_cli_main
#include "extend_q6.cpp"
#undef main
#include <chrono>
#include <fstream>
#include <iomanip>
#include <set>
#include <sys/resource.h>

namespace bench {
using Clock = std::chrono::steady_clock;
using Edge = std::pair<int,int>;
constexpr int instances = 1000, repetitions = 5;
std::mt19937 generator(20261203);
template<class Container> void permute(Container& values) {
    for (size_t i = values.size(); i > 1; --i)
        std::swap(values[i-1],values[static_cast<std::uint32_t>(generator())%i]);
}
Mask auto_image(Mask set) {
    std::array<int,6> p{0,1,2,3,4,5}; permute(p);
    int delta = generator() % 64;
    Mask image = 0;
    for (;set;set&=set-1) {
        int x=first(set), z=delta;
        for(int i=0;i<6;++i) if(x&(1<<i)) z^=1<<p[i];
        image|=bit(z);
    }
    return image;
}
Mask independent_holes(int each) {
    std::vector<int> evens,odds;
    for(int v=0;v<64;++v) if(!__builtin_parity(static_cast<unsigned>(v))) evens.push_back(v);
    permute(evens); Mask holes=0,forbidden=0;
    for(int i=0;i<each;++i) {
        holes|=bit(evens[i]);
        for(int j=0;j<6;++j) forbidden|=bit(evens[i]^(1<<j));
    }
    for(int v=0;v<64;++v)
        if(__builtin_parity(static_cast<unsigned>(v)) && !(forbidden&bit(v))) odds.push_back(v);
    if(int(odds.size())<each) return ~Mask{0};
    permute(odds);
    for(int i=0;i<each;++i) holes|=bit(odds[i]);
    return holes;
}
// A randomized ordering of augmentations in the bipartite graph Q6 minus H.
bool fill_complement(Mask holes, Matching& m) {
    Matching column; column.fill(-1);
    std::vector<int> rows;
    std::array<std::array<int,6>,64> adjacent{};
    for(int v=0;v<64;++v) if(!(holes&bit(v))&&!__builtin_parity(static_cast<unsigned>(v))){
        rows.push_back(v);
        for(int j=0;j<6;++j) adjacent[v][j]=v^(1<<j);
        permute(adjacent[v]);
    }
    permute(rows);
    Mask seen;
    auto augment=[&](auto& self,int v)->bool {
        for(int w:adjacent[v]) if(!((holes|seen)&bit(w))){
            seen|=bit(w);
            if(column[w]<0||self(self,column[w])){column[w]=v;return true;}
        }
        return false;
    };
    for(int v:rows){seen=0;if(!augment(augment,v))return false;}
    m=empty_matching();
    for(int w=0;w<64;++w) if(column[w]>=0) add(m,w,column[w]);
    return true;
}
Matching greedy(int target) {
    std::vector<Edge> edges;
    for(int u=0;u<64;++u) for(int j=0;j<6;++j) if(u<(u^(1<<j))) edges.emplace_back(u,u^(1<<j));
    for(;;) {
        Matching m=empty_matching();permute(edges);int size=0;
        for(auto [u,v]:edges) if(m[u]<0&&m[v]<0){
            add(m,u,v);if(++size==target)return m;
        }
    }
}
std::array<int,6> directions(const Matching& m) {
    std::array<int,6> freq{};
    for(int v=0;v<64;++v) if(m[v]>v) ++freq[__builtin_ctz(unsigned(m[v]^v))];
    return freq;
}
bool maximal(const Matching& m) {
    for(int v=0;v<64;++v)if(m[v]<0)
        for(int j=0;j<6;++j)if(m[v^(1<<j)]<0)return false;
    return true;
}
bool independently_valid(const Matching& m, const Order& cycle) {
    std::array<int,64> position; position.fill(-1);
    for(int i=0;i<64;++i) {
        if(cycle[i]<0||cycle[i]>63||position[cycle[i]]>=0)return false;
        position[cycle[i]]=i;
    }
    for(int v=0;v<64;++v){
        int w=cycle[(position[v]+1)%64];
        if(__builtin_popcount(static_cast<unsigned>(v^w))!=1)return false;
        if(m[v]>=0 && std::abs(position[m[v]]-position[v])!=1 &&
           std::abs(position[m[v]]-position[v])!=63)return false;
    }
    return true;
}
struct Record {double p50,p95,max;};
Record summary(std::vector<double>& v) {
    std::sort(v.begin(),v.end());
    auto quantile=[&](size_t numerator){return v[(numerator*v.size()+99)/100-1];};
    return {quantile(50),quantile(95),v.back()};
}
template<class Factory>
void measure(const std::string& tag,int size,int limit,Factory make){
    std::set<Matching> unique;
    std::uint64_t hash=UINT64_C(14695981039346656037);
    std::vector<double> times;
    int six=0,nonaugmentable=0;
    while(int(unique.size())<limit) {
        Matching m=make();
        if(!unique.insert(m).second)continue;
        auto freq=directions(m);
        if(std::accumulate(freq.begin(),freq.end(),0)!=size)throw std::runtime_error("bad sample size");
        if(*std::min_element(freq.begin(),freq.end())>0)++six;
        if(maximal(m))++nonaugmentable;
        for(int v:m){hash^=static_cast<std::uint8_t>(v+1);hash*=UINT64_C(1099511628211);}
        (void)Extension(m).run(); // One warm-up, followed by five timed calls.
        std::array<long long,repetitions> sample{};
        for(auto& duration:sample){
            auto begin=Clock::now();
            Order c=Extension(m).run();
            auto end=Clock::now();
            if(!independently_valid(m,c))throw std::runtime_error("invalid witness");
            duration=std::chrono::duration_cast<std::chrono::nanoseconds>(end-begin).count();
        }
        std::sort(sample.begin(),sample.end());
        times.push_back(sample[repetitions/2]/1000.0);
    }
    auto s=summary(times);
    std::cout<<tag<<','<<size<<','<<unique.size()<<','<<six<<','<<nonaugmentable<<','
             <<std::fixed<<std::setprecision(3)<<s.p50<<','<<s.p95<<','<<s.max<<','
             <<std::hex<<std::setfill('0')<<std::setw(16)<<hash<<std::dec<<'\n';
}
}
int main(int argc,char** argv){
    using namespace bench;
    try{
        if(argc!=2)throw std::runtime_error("usage: benchmark example_matching.txt");
        std::ifstream f(argv[1]);if(!f)throw std::runtime_error("missing reference input");
        Matching example=parse(f), parallel=empty_matching();
        for(int v=0;v<64;v+=2)add(parallel,v,v+1);
        std::cout<<"group,edges,distinct,all_six_directions,maximal,median_us,p95_us,max_us,input_fnv1a64\n";
        measure("empty",0,1,[]{return empty_matching();});
        measure("one_direction",32,1,[&]{return parallel;});
        measure("specified",29,1,[&]{return example;});
        for(int s:{8,16})measure("greedy",s,instances,[&]{return greedy(s);});
        for(int s:{24,28,29,30,31,32})measure(s==24?"min_size_maximal":"independent_holes",s,instances,[&]{
            Matching m;
            for(;;){
                Mask h=s==24?auto_image(UINT64_C(0x6996000000009669)):independent_holes(32-s);
                if(h!=~Mask{0}&&fill_complement(h,m))return m;
            }
        });
        struct rusage usage{};
        if(getrusage(RUSAGE_SELF,&usage)==0)
            std::cerr<<"peak_rss_native="<<usage.ru_maxrss<<" (KiB on Linux)\n";
    }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}

/*
   Count all inclusion-maximal matchings of Q5-S by size.
   Usage: ./count_maximal 00000009 00000087 ...
   Each S is a hexadecimal 32-bit mask of vertices deleted before matching.
   The recursion processes the even vertices in numerical order, assigning
   each either an odd mate or a promise to cover each of its odd neighbors.
*/
#include <array>
#include <bit>
#include <cstdint>
#include <iostream>
#include <vector>
#include <string>
#include <algorithm>
#include <iomanip>
#include <numeric>
using Mask=std::uint32_t;
struct Census {
  std::vector<Mask> adjacent;
  std::vector<Mask> future;
  std::array<std::uint64_t,17> total{};
  explicit Census(Mask ports) {
    for (unsigned v=0;v<32;++v) {
      if ((ports>>v&1) || std::popcount(v)%2) continue;
      Mask neighbors=0;
      for(unsigned j=0;j<5;++j) neighbors|=Mask{1}<<(v^(1u<<j));
      adjacent.push_back(neighbors & ~ports);
    }
    future.resize(adjacent.size()+1);
    for (int i=int(adjacent.size())-1; i>=0;--i) future[i]=future[i+1]|adjacent[i];
  }
  void count(unsigned i, Mask used, Mask promised) {
    if (promised & ~future[i]) return;
    if (i==adjacent.size()) {
      ++total[std::popcount(used)]; return;
    }
    Mask choices=adjacent[i]&~used;
    // Leave this even vertex unmatched. Maximality forces all its neighbors
    // into the matching, possibly at any later even vertex.
    count(i+1,used,promised|choices);
    // Otherwise match it to one of the currently unused odd neighbors.
    while (choices) {
      Mask b=choices&-choices; choices-=b;
      count(i+1,used|b,promised&~b);
    }
  }
};
int main(int argc, char** argv) {
  for(int i=1;i<argc;++i) {
    Mask ports=static_cast<Mask>(std::stoul(argv[i],nullptr,16));
    Census c(ports); c.count(0,0,0);
    std::cout << std::hex << std::setfill('0') << std::setw(8) << ports
              << std::dec << " total=" << std::accumulate(c.total.begin(),c.total.end(),std::uint64_t{});
    for(unsigned k=0;k<c.total.size();++k) if(c.total[k]) std::cout<<" "<<k<<"="<<c.total[k];
    std::cout<<std::endl;
  }
}

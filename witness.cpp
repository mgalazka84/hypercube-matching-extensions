// Build Hamilton path witnesses through a near-perfect matching of Q6.
// Input lines: holes a,b, followed by 31 edges encoded as 64*x+y.
// Output lines: instance, source, target, attempts, then the 64 vertices.
// Build with c++ -std=c++17 -O3 witness.cpp -o witness.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <numeric>
using namespace std;

using Neighbors = array<int, 6>;

struct SplitMix {
    uint64_t state;
    uint64_t next() {
        uint64_t x = (state += UINT64_C(0x9e3779b97f4a7c15));
        x = (x ^ (x >> 30)) * UINT64_C(0xbf58476d1ce4e5b9);
        x = (x ^ (x >> 27)) * UINT64_C(0x94d049bb133111eb);
        return x ^ (x >> 31);
    }
    template<typename Iter> void shuffle(Iter begin, Iter end) {
        for (auto count = end - begin; count > 1; --count)
            iter_swap(begin + count - 1, begin + next() % count);
    }
};

struct Pilot {
    array<int, 64> prescribed;
    int a, b;
    SplitMix rng{55178399};
    // Augment row-to-column matchings in a bipartite graph. If the opposite
    // hole is internal, column 64 is a second copy of this hole.
    array<array<int, 7>, 64> candidates;
    array<int, 64> count{};
    array<int, 65> assigned{}, mark{};
    int stamp = 0;
    bool augment(int row) {
        for (int j = 0; j < count[row]; ++j) {
            int col = candidates[row][j];
            if (mark[col] == stamp) continue;
            mark[col] = stamp;
            if (assigned[col] == -1 || augment(assigned[col])) {
                assigned[col] = row;
                return true;
            }
        }
        return false;
    }

    bool find_path(int source, int target, int& attempts, array<int,64>& path) {
        const int other = source == a ? b : a;
        const int parity = __builtin_parity(static_cast<unsigned>(source));
        array<int,32> rows;
        int nrows = 0;
        for (int x = 0; x < 64; ++x) {
            if (__builtin_parity(static_cast<unsigned>(x)) != parity) continue;
            rows[nrows++] = x;
            count[x] = 0;
            for (int bit=0; bit<6; ++bit) {
                int y = x ^ (1 << bit);
                if (y == prescribed[x] || (target != other && y == target)) continue;
                candidates[x][count[x]++] = y;
                if (target != other && y == other) candidates[x][count[x]++] = 64;
            }
        }
        for (attempts = 1; attempts <= 20000; ++attempts) {
            assigned.fill(-1);
            rng.shuffle(rows.begin(), rows.end());
            for (int x : rows)
                rng.shuffle(candidates[x].begin(), candidates[x].begin()+count[x]);
            for (int x : rows) {
                ++stamp;
                if (!augment(x)) return false;
            }
            array<array<int,2>,64> adj;
            array<int,64> degree{};
            for (int x=0; x<64; ++x) {
                if (prescribed[x] >= 0) adj[x][degree[x]++] = prescribed[x];
            }
            for (int col=0; col<=64; ++col) {
                int x = assigned[col];
                if (x < 0) continue;
                int y = col == 64 ? other : col;
                adj[x][degree[x]++] = y;
                adj[y][degree[y]++] = x;
            }
            int prev = -1, cur = source;
            for (int i=0; i<64; ++i) {
                path[i] = cur;
                if (cur == target) {
                    if (i==63) return true;
                    break;
                }
                int next = adj[cur][0] != prev ? adj[cur][0] : adj[cur][1];
                prev = cur;
                cur = next;
            }
        }
        return false;
    }
};

int main() {
    ios::sync_with_stdio(false);
    Pilot s;
    int idx=0;
    while (cin >> s.a >> s.b) {
        s.prescribed.fill(-1);
        for (int i=0; i<31; ++i) {
            int edge;
            if (!(cin >> edge) || edge < 0 || edge >= 4096) return 2;
            int x = edge / 64, y = edge % 64;
            int diff = x^y;
            if (__builtin_popcount(static_cast<unsigned>(diff)) != 1 ||
                s.prescribed[x] != -1 || s.prescribed[y] != -1) return 2;
            s.prescribed[x] = y;
            s.prescribed[y] = x;
        }
        if (s.a<0 || s.a>=64 || s.b<0 || s.b>=64 ||
            s.prescribed[s.a]!=-1 || s.prescribed[s.b]!=-1 || s.a==s.b) return 2;
        for (int source : {s.a, s.b}) for (int target=0; target<64; ++target) {
            if (__builtin_parity(static_cast<unsigned>(target^source)) != 1 ||
                (source == s.b && target == s.a)) continue;
            int attempts;
            array<int,64> path;
            if (!s.find_path(source, target, attempts, path)) {
                cerr << "Unresolved instance " << idx << ", endpoints " << source
                     << ' ' << target << '\n';
                return 1;
            }
            cout << idx << ' ' << source << ' ' << target << ' ' << attempts;
            for (int v : path) cout << ' ' << v;
            cout << '\n';
        }
        ++idx;
    }
}

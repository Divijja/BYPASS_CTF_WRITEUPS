// Infer the hidden per-keypress wheel moves in samples.json.
//
// Assumes only what the calibration traces show: each press moves a connected
// piece of the wheel tree by +1/-1, and a wheel usually keeps its direction.
// Every candidate state must encrypt the next letter correctly and still be able
// to reach the next word-end windows. A beam search plus a forward-backward pass
// then gives the probability of each move.
//
// g++ -O3 -march=native -o infer_moves 2_infer_moves.cpp
// ./infer_moves 20000 > moves.txt      (reads in.txt; takes several minutes)
//
// Output: message press rank probability moved_mask reversed_mask w0..w9
#include <bits/stdc++.h>
using namespace std;
typedef unsigned long long u64;
int W[10][26], lp[10], par[10];
struct St {
  u64 k;
  double f, b;
};  // k: 5bit*10 windows, dirs bits 50..59
struct Ed {
  int a, b;
  int mv;
  int sg;
  float p;
};
int main(int c, char** v) {
  size_t BEAM = atoi(v[1]);
  double PF = 0.12;
  ifstream in("in.txt");
  for (auto& r : W)
    for (int& x : r) in >> x;
  for (int& x : lp) in >> x;
  for (int& x : par) in >> x;
  vector<pair<int, double>> mv;
  int cnt[11] = {0};
  vector<int> ms;
  for (int s = 1; s < 1024; s++) {
    int tops = 0;
    for (int w = 0; w < 10; w++)
      if (s >> w & 1)
        if (par[w] < 0 || !(s >> par[w] & 1)) tops++;
    if (tops == 1) {
      ms.push_back(s);
      int n = __builtin_popcount(s);
      if (n == 1)
        cnt[(s >= 32) ? 0 : 1]++;
      else
        cnt[n]++;
    }
  }
  for (int s : ms) {
    int n = __builtin_popcount(s);
    double p;
    if (n == 1)
      p = s >= 32 ? .4 / cnt[0] : .03 / cnt[1];
    else if (n == 2)
      p = .35 / cnt[2];
    else if (n == 3)
      p = .09 / cnt[3];
    else
      p = .13 / 7 / cnt[n];
    mv.push_back({s, p});
  }
  int N;
  in >> N;
  for (int q = 0; q < N; q++) {
    int L, nw;
    in >> L >> nw;
    int st[10];
    for (int& x : st) in >> x;
    string p, ct;
    in >> p >> ct;
    vector<int> wl(nw);
    for (int& x : wl) in >> x;
    vector<array<int, 10>> we(nw);
    for (auto& a : we)
      for (int& x : a) in >> x;
    vector<int> wi(L), rem(L);
    {
      int t = 0;
      for (int i = 0; i < nw; i++)
        for (int j = 0; j < wl[i]; j++, t++) {
          wi[t] = i;
          rem[t] = wl[i] - 1 - j;
        }
    }
    vector<vector<St>> ly(L + 1);
    vector<vector<Ed>> es(L);
    u64 k = 0;
    for (int w = 0; w < 10; w++) k |= (u64)st[w] << (5 * w);
    ly[0].push_back({k, 1, 0});
    for (int t = 0; t < L; t++) {
      unordered_map<u64, int> ix;
      auto& nx = ly[t + 1];
      for (int i = 0; i < (int)ly[t].size(); i++) {
        auto s = ly[t][i];
        int w0[10];
        for (int w = 0; w < 10; w++) w0[w] = s.k >> (5 * w) & 31;
        int d = s.k >> 50;
        // needed deltas
        int need[10], nn = 0;
        for (int w = 0; w < 10; w++) {
          need[w] = ((we[wi[t]][w] - w0[w]) % 26 + 26 + 13) % 26 - 13;
        }
        for (auto& [mm, pp] : mv) {  // flips
          int bits[10], n = 0;
          for (int w = 0; w < 10; w++)
            if (mm >> w & 1) bits[n++] = w;
          for (int fl = 0; fl < (1 << n); fl++) {
            int nf = __builtin_popcount(fl);
            if (nf > 2) continue;
            if (s.f * 0 + 0) break;
            int n2[10];
            memcpy(n2, w0, sizeof n2);
            int d2 = d;
            int sg = 0;
            bool ok = true;
            double pr = pp;
            for (int j = 0; j < n; j++) {
              int w = bits[j];
              int neg = (d >> w & 1) ^ (fl >> j & 1);
              pr *= (fl >> j & 1) ? PF : 1 - PF;
              if (neg)
                d2 |= 1 << w, sg |= 1 << w;
              else
                d2 &= ~(1 << w);
              n2[w] = (w0[w] + (neg ? 25 : 1)) % 26;
            }
            if (nf && t == 0) continue;
            for (int w = 0; w < 10 && ok; w++) {
              int nd = need[w];
              if (mm >> w & 1) nd -= (sg >> w & 1) ? -1 : 1;
              if (abs(nd) > rem[t]) ok = false;
            }
            if (!ok) continue;
            if (t + 1 < L) {
              int x = p[t + 1] - 65;
              for (int a = 0; a < 10; a++) {
                int w = lp[a];
                x = (W[w][(x + n2[w]) % 26] - n2[w] + 26) % 26;
              }
              if (x != ct[t + 1] - 65) continue;
            }
            u64 k2 = (u64)d2 << 50;
            for (int w = 0; w < 10; w++) k2 |= (u64)n2[w] << (5 * w);
            auto it = ix.find(k2);
            int id;
            if (it == ix.end()) {
              id = nx.size();
              ix[k2] = id;
              nx.push_back({k2, 0, 0});
            } else
              id = it->second;
            nx[id].f += s.f * pr;
            es[t].push_back({i, id, mm, sg, (float)pr});
          }
        }
      }
      if (nx.empty()) {
        fprintf(stderr, "dead %d %d\n", q, t);
        break;
      }
      if (nx.size() > BEAM) {
        vector<int> o(nx.size());
        iota(o.begin(), o.end(), 0);
        // heuristic: f penalised by remaining distance
        vector<double> h(nx.size());
        for (size_t i = 0; i < nx.size(); i++) {
          double D = 0;
          for (int w = 0; w < 10; w++) {
            int nd = ((we[wi[t]][w] - (int)(nx[i].k >> (5 * w) & 31)) % 26 + 39) % 26 - 13;
            double r = rem[t];
            double mu = 0.25 * r * ((nx[i].k >> (50 + w) & 1) ? -.8 : .8), vv = 0.3 * r + 0.05;
            D -= (nd - mu) * (nd - mu) / (2 * vv);
          }
          h[i] = log(nx[i].f) + D;
        }
        nth_element(o.begin(), o.begin() + BEAM, o.end(),
                    [&](int a, int b) { return h[a] > h[b]; });
        vector<int> mp(nx.size(), -1);
        vector<St> n3;
        for (size_t i = 0; i < BEAM; i++) {
          mp[o[i]] = i;
          n3.push_back(nx[o[i]]);
        }
        nx.swap(n3);
        vector<Ed> e2;
        for (auto e : es[t])
          if (mp[e.b] >= 0) {
            e.b = mp[e.b];
            e2.push_back(e);
          }
        es[t].swap(e2);
      }
      double z = 0;
      for (auto& s : nx) z += s.f;
      for (auto& s : nx) s.f /= z;
    }
    fprintf(stderr, "msg %d final %zu\n", q, ly[L].size());
    if (ly[L].empty()) continue;
    for (auto& s : ly[L]) s.b = 1;
    for (int t = L - 1; t >= 0; t--) {
      for (auto& e : es[t]) ly[t][e.a].b += e.p * ly[t + 1][e.b].b;
      double z = 0;
      for (auto& s : ly[t]) z = max(z, s.b);
      for (auto& s : ly[t]) s.b /= z;
    }
    for (int t = 0; t < L; t++) {
      map<array<u64, 3>, double> ps;
      double z = 0;
      for (auto& e : es[t]) {
        double g = ly[t][e.a].f * e.p * ly[t + 1][e.b].b;
        z += g;
        ps[{ly[t][e.a].k & ((1ull << 50) - 1), (u64)e.mv, (u64)e.sg}] += g;
      }
      vector<pair<double, array<u64, 3>>> o;
      for (auto& x : ps) o.push_back({x.second / z, x.first});
      sort(o.rbegin(), o.rend());
      for (size_t i = 0; i < min<size_t>(3, o.size()); i++) {
        printf("%d %d %zu %.4f %d %d", q, t, i, o[i].first, (int)o[i].second[1],
               (int)o[i].second[2]);
        for (int w = 0; w < 10; w++) printf(" %d", (int)(o[i].second[0] >> (5 * w) & 31));
        puts("");
      }
    }
  }
}

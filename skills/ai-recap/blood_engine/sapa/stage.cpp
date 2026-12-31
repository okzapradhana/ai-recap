#include <algorithm>
#include <cmath>
#include <vector>
using namespace std;
struct V {
  float x, y, z;
  V operator+(V b) const { return {x + b.x, y + b.y, z + b.z}; }
  V operator-(V b) const { return {x - b.x, y - b.y, z - b.z}; }
  V operator*(float k) const { return {x * k, y * k, z * k}; }
  V cross(V b) const {
    return {y * b.z - z * b.y, z * b.x - x * b.z, x * b.y - y * b.x};
  }
  float dot(V b) const { return x * b.x + y * b.y + z * b.z; }
  V unit() const { return *this * (1.f / sqrtf(dot(*this) + 1e-10f)); }
};
V color(int c) {
  return {float(c >> 16), float((c >> 8) & 255), float(c & 255)};
}
int W = 2160, H = 3840;
vector<float> depth(W *H);
unsigned char *out;
float yaw, zoom, pan, lift, storm, night, flash;
V project(V p) {
  float x = p.x - 540, y = p.y - 650, z = p.z;
  float a = x * cosf(yaw) + z * sinf(yaw), b = z * cosf(yaw) - x * sinf(yaw);
  float k = zoom * 2 * 3000 / (3000 - b + .145f * y);
  return {1080 + pan * 2 + a * k, 2190 + lift * 2 + (y + .145f * b) * k,
          b - .145f * y};
}
unsigned char pixelByte(float v) { return clamp(v, 0.f, 255.f); }
void tri(V a, V b, V c, V base, float lit) {
  V d = b - a, e = c - a, n = d.cross(e).unit();
  if (n.z < 0)
    n = n * (-1);
  float top = max(0.f, n.dot({-.52f, -.76f, .4f})),
        rim = max(0.f, n.dot({-.83f, -.46f, -.3f}));
  float key = .62 + .5 * top + .11 * n.z;
  V col = {base.x * key * (1.06f - .27f * storm - .19f * night),
           base.y * key * (.99f - .16f * storm),
           base.z * key * (.92f + .24f * storm + .26f * night)};
  col = col + V{13, 10, 27} * (1 - top) +
        V{96 - 50 * night, 60 + 30 * night, 20 + 122 * night} * (rim * rim) +
        V{140, 60, 75} * (flash * (.2 + abs(n.x)));
  col = col * (1 - lit) + base * lit;
  a = project(a);
  b = project(b);
  c = project(c);
  d = b - a;
  e = c - a;
  float det = d.x * e.y - d.y * e.x;
  if (abs(det) < .001)
    return;
  int l = max(0, int(min({a.x, b.x, c.x}))),
      r = min(W - 1, int(max({a.x, b.x, c.x})));
  int t = max(0, int(min({a.y, b.y, c.y}))),
      u = min(H - 1, int(max({a.y, b.y, c.y})));
  for (int j = t; j <= u; j++)
    for (int i = l; i <= r; i++) {
      float f = ((i - a.x) * e.y - (j - a.y) * e.x) / det,
            g = ((j - a.y) * d.x - (i - a.x) * d.y) / det;
      if (f < -.0001 || g < -.0001 || f + g > 1.0001)
        continue;
      int h = j * W + i;
      float z = a.z + f * d.z + g * e.z;
      if (z < depth[h])
        continue;
      depth[h] = z;
      auto p = out + h * 4;
      p[0] = pixelByte(col.x);
      p[1] = pixelByte(col.y);
      p[2] = pixelByte(col.z);
      p[3] = 255;
    }
}
extern "C" void render(unsigned char *dst, double *rows, int count,
                       double *cam) {
  out = dst;
  fill(depth.begin(), depth.end(), -9999);
  yaw = cam[0];
  zoom = cam[1];
  pan = cam[2];
  lift = cam[3];
  storm = cam[4];
  night = cam[5];
  flash = cam[6];
  for (int h = 0; h < count; h++) {
    double *p = rows + 13 * h;
    int mode = p[0], N = p[1];
    V col = color(p[2]);
    float lit = p[3];
    V a{float(p[4]), float(p[5]), float(p[6])},
        b{float(p[7]), float(p[8]), float(p[9])},
        c{float(p[10]), float(p[11]), float(p[12])};
    if (mode == 2) {
      tri(a, b, c, col, lit);
      continue;
    }
    V X, Y, Z;
    if (mode == 1) {
      Z = (b - a).unit();
      X = Z.cross(abs(Z.z) < .9 ? V{0, 0, 1} : V{0, 1, 0}).unit();
      Y = Z.cross(X);
    } else {
      auto rot = [&](V v) {
        float y = v.y * cosf(c.z) - v.z * sinf(c.z),
              z = v.z * cosf(c.z) + v.y * sinf(c.z);
        float x = v.x * cosf(c.y) + z * sinf(c.y);
        return V{x * cosf(c.x) - y * sinf(c.x), x * sinf(c.x) + y * cosf(c.x),
                 z * cosf(c.y) - v.x * sinf(c.y)};
      };
      X = rot({b.x, 0, 0});
      Y = rot({0, 0, b.z});
      Z = rot({0, b.y, 0});
    }
    V ring[2][24];
    int m = mode ? 1 : N / 2;
    for (int k = 0; k <= m; k++) {
      float v = 3.14159265 * k / m;
      for (int i = 0; i < N; i++) {
        float q = 6.2831853 * (i + (mode ? 0 : .5 * (k % 2))) / N;
        V radial = X * cosf(q) + Y * sinf(q);
        ring[k % 2][i] = mode ? (k ? b : a) + radial * (k ? c.y : c.x)
                              : a + Z * cosf(v) + radial * sinf(v);
      }
      if (k)
        for (int i = 0; i < N; i++) {
          int j = (i + 1) % N;
          auto r = ring[k % 2], s = ring[1 - k % 2];
          if (mode || k % 2) {
            tri(s[i], s[j], r[i], col, lit);
            tri(r[i], r[j], s[j], col, lit);
          } else {
            tri(r[i], r[j], s[i], col, lit);
            tri(s[i], s[j], r[j], col, lit);
          }
          if (mode) {
            tri(a, s[i], s[j], col, lit);
            tri(b, r[i], r[j], col, lit);
          }
        }
    }
  }
  // Short-range occlusion at contacts
  for (int y = 34; y < H - 34; y++)
    for (int x = 34; x < W - 34; x++) {
      int i = y * W + x;
      if (depth[i] < -9000)
        continue;
      float shade = 1;
      for (int k : {6, 17, 32})
        for (int d : {k, -k, k * W, -k * W}) {
          float dz = depth[i + d] - depth[i];
          if (dz > k * .42f && dz < 110)
            shade -= .035f;
        }
      for (int j = 0; j < 3; j++)
        out[i * 4 + j] *= shade;
    }
}

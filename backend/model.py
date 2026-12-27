import torch
from torch import nn
from torch.nn import functional as F


class Attention(nn.Module):
    def __init__(self, c):
        super().__init__()
        k = max(4, c // 8)
        self.channel = nn.Sequential(
            nn.AdaptiveAvgPool2d(1),
            nn.Conv2d(c, k, 1),
            nn.ReLU(),
            nn.Conv2d(k, c, 1),
            nn.Sigmoid(),
        )
        self.spatial = nn.Sequential(nn.Conv2d(2, 1, 7, padding=3), nn.Sigmoid())

    def forward(self, x):
        x = x * self.channel(x)
        stats = torch.cat([x.mean(1, keepdim=True), x.amax(1, keepdim=True)], 1)
        return x * self.spatial(stats)


class Residual(nn.Module):
    def __init__(self, a, b, att=False):
        super().__init__()
        self.body = nn.Sequential(
            nn.Conv2d(a, b, 3, padding=1),
            nn.GroupNorm(8, b),
            nn.SiLU(),
            nn.Conv2d(b, b, 3, padding=1),
            nn.GroupNorm(8, b),
        )
        self.att = Attention(b) if att else nn.Identity()
        self.skip = nn.Conv2d(a, b, 1) if a != b else nn.Identity()

    def forward(self, x):
        return F.silu(self.skip(x) + self.att(self.body(x)))


class Atrous(nn.Module):
    def __init__(self, c):
        super().__init__()
        self.branches = nn.ModuleList(
            nn.Conv2d(c, c // 4, 3, padding=r, dilation=r) for r in (1, 3, 6, 12)
        )
        self.fuse = nn.Conv2d(c, c, 1)

    def forward(self, x):
        z = torch.cat([F.silu(b(x)) for b in self.branches], 1)
        return x + self.fuse(z)


class RestoreNet(nn.Module):
    def __init__(self):
        super().__init__()
        ch = [32, 64, 128, 256, 512]
        self.stem = nn.Conv2d(3, ch[0], 3, padding=1)
        self.enc = nn.ModuleList(Residual(c, c, i >= 3) for i, c in enumerate(ch))
        self.down = nn.ModuleList(
            nn.Conv2d(a, b, 2, stride=2) for a, b in zip(ch, ch[1:])
        )
        self.mid = Atrous(ch[-1])
        self.dec = nn.ModuleList(
            Residual(ch[i] + ch[i - 1], ch[i - 1]) for i in range(4, 0, -1)
        )
        self.out = nn.Conv2d(ch[0], 3, 3, padding=1)
        nn.init.zeros_(self.out.weight)
        nn.init.zeros_(self.out.bias)

    def forward(self, x):
        z = self.stem(x)
        skips = []
        for i, block in enumerate(self.enc):
            z = block(z)
            if i < 4:
                skips.append(z)
                z = self.down[i](z)
        z = self.mid(z)
        for block, skip in zip(self.dec, reversed(skips)):
            z = F.interpolate(
                z, size=skip.shape[-2:], mode="bilinear", align_corners=False
            )
            z = block(torch.cat([z, skip], 1))
        return x + self.out(z)

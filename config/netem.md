# Lossy-network condition

Applied on the client's (A) egress interface only, during the "lossy" session tests:

```
tc qdisc replace dev ens7 root netem delay 20ms loss 1%
...
tc qdisc del dev ens7 root
```

# MTU

Both hosts are set together with `scripts/measurement/*/mtuayar <MTU>` (link MTU 400, 800 or 1500 bytes).
The WireGuard interface MTU is set to link MTU - 60 bytes (IPv4 20 + UDP 8 + WireGuard 32) by `wgmtu`,
which is called from `PostUp` in wg0/wg1. For IPsec, the kernel lowers the TCP MSS by the ESP overhead itself.
Jumbo frames (MTU > 1500) did not pass the A-B path and were not tested.

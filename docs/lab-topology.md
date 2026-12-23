# Lab Topology

Short explanation of what `topology.example.yml` builds and which protocol runs
where. See the diagram in the main [README](../README.md) for the visual layout.

## Roles

| Node(s) | Role |
| --- | --- |
| `sdwan-manager`, `sdwan-controller`, `sdwan-validator` | SD-WAN control plane (vManage, vSmart, vBond) |
| `edge1`, `edge2`, `edge3` | cEdge routers, one per site, SD-WAN managed mode |
| `d1`, `d2`, `d3` | Site LAN routers ("CE" router), one per site |
| `h1`, `h2`, `h3` | End hosts, one per site, attached to `dX` |
| `mpls0`, `inet0` | Simulated WAN transport providers (MPLS and Internet) |

Each site is: `hX — dX — edgeX`, with `edgeX` also multi-homed to `mpls0` and
`inet0` as its two WAN transports.

## Protocols per link

- **`hX — dX`**: plain IPv4, no routing protocol (host default route).
- **`dX — edgeX`** (LAN side): should be **OSPF only**. This is what the real
  edge device runs — `--extra-routing` (see below) pushes `router ospf ...
  redistribute omp` on the edge's LAN interface, nothing else.
- **`edgeX — mpls0` / `edgeX — inet0`** (WAN transport side): **eBGP**. This
  simulates the provider handoff — `--extra-routing` pushes `router bgp
  <bgp_local_as>` on the edge with neighbors toward the MPLS and Internet
  gateways.
- **`dX — mpls0`**: eBGP. This is a deliberate **legacy path**, kept up
  independently of the SD-WAN fabric — see below for why.

## Why `dX — mpls0` eBGP exists

It models a **legacy WAN path each site kept before SD-WAN**, letting `hX`
reach other sites via MPLS alone, fabric down. The lab's point is to bring
`edgeX` up, have `dX` learn the same prefixes over OSPF too, and confirm
SD-WAN actually carries the `hX ↔ hX` traffic once both paths exist.

## `edgeX` is unmanaged by netlab

`edge1`/`edge2`/`edge3` are in the `unprovisioned` group — netlab computes
addressing for them (needed by `sdwan-automation generate`) but never pushes
config to them. Their real routing config comes only from `--extra-routing`
below, so any `module`/`bgp.as` set on them in the topology has no effect on
`dX`.

## `--extra-routing`

`sdwan-automation edges <targets> --extra-routing` pushes the edge-side
routing config directly (not through netlab) — see
[`README.md`](../README.md#edges-cedge) for the CLI flag and
`utils/sdwan_config.py::build_edge_extra_routing_config` for exactly what gets
rendered:

- LAN interface(s): OSPF area 0.0.0.0, redistributing OMP routes learned from
  the SD-WAN fabric.
- MPLS/Internet transport interfaces: eBGP to the simulated provider
  (`mpls_gw`, `inet_gw`), also redistributed into OMP so the fabric can reach
  the legacy/underlay side.

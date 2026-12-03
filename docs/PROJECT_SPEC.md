# Stability-Aware Predictive Routing for LEO Satellite Constellations

## Research Question

LEO topology changes are predictable from orbital mechanics. Can routing that
uses this knowledge beat reactive Link State and Distance Vector protocols on
latency, packet loss at handover, route stability, and control overhead?

> This document records the original target scope, not a feature inventory.
> Current implementation status is shown below.

## Module Status

* `src/constellation`: implemented orbit propagation and topology generation
* `src/routing`: implemented routing algorithms and discrete-event engine
* `scripts/`: implemented experiment and report runners
* `web/`: implemented static visualization of exported simulation data
* `src/sim`, `src/tcp`, `src/experiments`, and `src/viz`: placeholder packages

## Metrics

| Target metric | Current implementation |
|---|---|
| End-to-end latency | Mean and p99 route-level delay are measured; packet traffic and queues are not simulated. |
| Packet loss during handover | No packet-level loss model. Route blackholes/loops and dropped control messages are proxies only. |
| Route changes per minute | Measured from route changes during the simulation. |
| Control messages | Modelled message and byte counters; not measured wire traffic. |
| TCP throughput | Not implemented; there is no TCP traffic or throughput measurement. |

## Routers to Compare

1. **Link State (reactive):** A discrete-event link-state routing model.
2. **Distance Vector (reactive):** A discrete-event distance-vector routing model.
3. **SAPR (predictive):** The project's predictive routing design, evaluated
   using predicted link lifetime and route-stability policies.

The simulator's assumptions and detailed limitations are documented in
[`REPORT.md`](../REPORT.md).

import pytest
import yaml
import numpy as np
import networkx as nx
import os
import sys

# Ensure src can be imported
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from src.constellation import Constellation, TopologySeries

@pytest.fixture
def config():
    with open(os.path.join(os.path.dirname(__file__), "..", "config.yaml"), "r") as f:
        return yaml.safe_load(f)

def test_orbital_period(config):
    constellation = Constellation(config)
    a = 6371.0 + config['constellation']['altitude_km']
    mu = 398600.4418
    expected_t = 2 * np.pi * np.sqrt((a**3) / mu)
    assert np.isclose(constellation.period_s, expected_t)

def test_unsupported_simulation_timestep_is_rejected(config):
    config['simulation']['timestep_s'] = 0.5
    constellation = Constellation(config)

    with pytest.raises(ValueError, match='currently require 1.0-second snapshots'):
        TopologySeries(config, constellation)

def test_intra_plane_distances_constant(config):
    constellation = Constellation(config)
    ts = TopologySeries(config, constellation)
    
    g0 = ts.get_snapshot(0)
    g1000 = ts.get_snapshot(1000)
    
    for u, v, data in g0.edges(data=True):
        if data['link_type'] == 'intra':
            assert g1000.has_edge(u, v)
            d0 = data['distance_km']
            d1000 = g1000[u][v]['distance_km']
            assert np.isclose(d0, d1000, atol=1e-3)

def test_inter_plane_link_counts(config):
    config['constellation']['isl_inter_plane_max_lat_deg'] = 45
    constellation = Constellation(config)
    ts = TopologySeries(config, constellation)
    
    inter_counts = []
    intra_counts = []
    
    for t in [0, 500, 1000]:
        g = ts.get_snapshot(t)
        inter = sum(1 for _, _, d in g.edges(data=True) if d['link_type'] == 'inter')
        intra = sum(1 for _, _, d in g.edges(data=True) if d['link_type'] == 'intra')
        inter_counts.append(inter)
        intra_counts.append(intra)
    
    assert len(set(inter_counts)) > 1, "Inter-plane links should churn with cutoff=45"
    assert len(set(intra_counts)) == 1, "Intra-plane links should not change"

def test_zero_isl_churn_with_null_cutoff(config):
    config['constellation']['isl_inter_plane_max_lat_deg'] = None
    constellation = Constellation(config)
    ts = TopologySeries(config, constellation)
    
    inter_counts = []
    for t in [0, 500, 1000]:
        g = ts.get_snapshot(t)
        inter = sum(1 for _, _, d in g.edges(data=True) if d['link_type'] == 'inter')
        inter_counts.append(inter)
        
    assert len(set(inter_counts)) == 1, "Inter-plane links should NOT churn with cutoff=None"

def test_no_links_above_cutoff(config):
    config['constellation']['isl_inter_plane_max_lat_deg'] = 45
    constellation = Constellation(config)
    ts = TopologySeries(config, constellation)
    
    g = ts.get_snapshot(0)
    for u, v, d in g.edges(data=True):
        if d['link_type'] == 'inter':
            lat_u = np.abs(np.degrees(np.arcsin(g.nodes[u]['pos'][2] / np.linalg.norm(g.nodes[u]['pos']))))
            lat_v = np.abs(np.degrees(np.arcsin(g.nodes[v]['pos'][2] / np.linalg.norm(g.nodes[v]['pos']))))
            assert lat_u <= 45.0 + 1e-5
            assert lat_v <= 45.0 + 1e-5

def test_ground_station_visibility(config):
    constellation = Constellation(config)
    ts = TopologySeries(config, constellation)
    g0 = ts.get_snapshot(0)
    
    gs_nodes = [n for n in g0.nodes() if g0.nodes[n]['type'] == 'ground_station']
    has_sat = 0
    for gs in gs_nodes:
        if len(list(g0.neighbors(gs))) > 0:
            has_sat += 1
    assert has_sat > 0

def test_intra_plane_distance_below_max(config):
    constellation = Constellation(config)
    ts = TopologySeries(config, constellation)
    g = ts.get_snapshot(0)
    for u, v, d in g.edges(data=True):
        if d['link_type'] == 'intra':
            assert d['distance_km'] <= config['constellation']['isl_max_range_km']

def test_full_graph_connected_null_cutoff(config):
    config['constellation']['isl_inter_plane_max_lat_deg'] = None
    constellation = Constellation(config)
    ts = TopologySeries(config, constellation)
    for t in [0, 1000, 2000, 3000]:
        g = ts.get_snapshot(t)
        sat_nodes = [n for n in g.nodes() if g.nodes[n]['type'] == 'satellite']
        sat_g = g.subgraph(sat_nodes)
        assert nx.is_connected(sat_g), f"Satellite graph disconnected at t={t}"

def test_continuous_ground_station_visibility(config):
    constellation = Constellation(config)
    ts = TopologySeries(config, constellation)
    
    # Check across multiple times
    for t in [0, 500, 1000, 1500, 2000]:
        g = ts.get_snapshot(t)
        gs_nodes = [n for n in g.nodes() if g.nodes[n]['type'] == 'ground_station']
        for gs in gs_nodes:
            sats_in_view = [v for v in g.neighbors(gs) if g.nodes[v]['type'] == 'satellite']
            assert len(sats_in_view) > 0, f"{gs} has no satellites in view at t={t}"

def test_no_link_crosses_seam(config):
    constellation = Constellation(config)
    ts = TopologySeries(config, constellation)
    g0 = ts.get_snapshot(0)
    
    P = config['constellation']['planes']
    S = config['constellation']['sats_per_plane']
    
    plane_0_sats = [f"sat_{s}" for s in range(S)]
    plane_last_sats = [f"sat_{((P-1)*S) + s}" for s in range(S)]
    
    for u in plane_0_sats:
        for v in plane_last_sats:
            assert not g0.has_edge(u, v)

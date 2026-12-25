"""
network_service.py
-------------------
Feature D: Customer / Device / Location network intelligence.

Uses a lightweight in-memory networkx graph -- explicitly NOT a graph
database, per the project's "don't overengineer" rule. Rebuilt on demand
from the SQLite customers table, which is small enough (hackathon scale)
that this is fast.

IMPORTANT FRAMING: shared devices/pincodes are surfaced as
"potentially coordinated behavior", never as proof of fraud. The evidence
is always shown alongside the flag so a human can judge it.
"""

import networkx as nx

from app.models.db_models import Customer, ReturnRequest


def _build_graph(db):
    g = nx.Graph()
    customers = db.query(Customer).all()

    device_map = {}
    pincode_map = {}
    for c in customers:
        g.add_node(c.customer_id, type="customer")
        if c.device_id:
            device_map.setdefault(c.device_id, []).append(c.customer_id)
        if c.pincode:
            pincode_map.setdefault(c.pincode, []).append(c.customer_id)

    for device_id, cust_ids in device_map.items():
        if len(cust_ids) > 1:
            for i in range(len(cust_ids)):
                for j in range(i + 1, len(cust_ids)):
                    g.add_edge(cust_ids[i], cust_ids[j], relation="shared_device", device_id=device_id)

    return g, device_map, pincode_map


def get_related_accounts(db, customer_id):
    g, device_map, _ = _build_graph(db)
    if customer_id not in g:
        return {"customer_id": customer_id, "related_accounts": [], "note": "No graph data for this customer yet."}

    related = list(g.neighbors(customer_id))
    evidence = []
    for other_id in related:
        edge = g.get_edge_data(customer_id, other_id)
        other_returns = db.query(ReturnRequest).filter_by(customer_id=other_id).all()
        evidence.append({
            "related_customer_id": other_id,
            "relation": edge.get("relation"),
            "shared_device_id": edge.get("device_id"),
            "their_categories_returned": list({r.product_category for r in other_returns}),
            "their_total_return_value": round(sum(r.order_value for r in other_returns), 2),
        })

    return {
        "customer_id": customer_id,
        "related_accounts": evidence,
        "flag": "Potentially coordinated return behavior detected." if evidence else None,
    }


def get_network_overview(db):
    """All connected clusters of size > 1 -- candidate coordinated-abuse rings."""
    g, device_map, _ = _build_graph(db)
    clusters = []
    for component in nx.connected_components(g):
        if len(component) < 2:
            continue
        member_ids = list(component)
        devices_involved = {
            device_id for device_id, custs in device_map.items()
            if any(c in member_ids for c in custs) and len(custs) > 1
        }
        returns = db.query(ReturnRequest).filter(ReturnRequest.customer_id.in_(member_ids)).all()
        clusters.append({
            "cluster_size": len(member_ids),
            "customer_ids": member_ids,
            "shared_devices": list(devices_involved),
            # customer<->device edges, so a UI can draw the actual graph
            "links": [
                {"customer_id": cid, "device_id": device_id}
                for device_id in devices_involved
                for cid in device_map[device_id]
                if cid in member_ids
            ],
            "categories_involved": list({r.product_category for r in returns}),
            "total_return_value": round(sum(r.order_value for r in returns), 2),
            "flag": "Potentially coordinated return behavior detected.",
        })

    clusters.sort(key=lambda c: c["total_return_value"], reverse=True)
    return clusters

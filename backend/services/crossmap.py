import networkx as nx
from sqlalchemy.orm import Session
from backend.models.controls import Control

RELATIONSHIP_TYPES = {
    "equivalent": "≡ Equivalent — same obligation, different regulatory source",
    "subset":     "⊂ Subset — compliance implies partial compliance in target",
    "overlap":    "≈ Overlap — same domain, different granularity",
    "conflict":   "✗ Conflict — same concept, incompatible legal scope",
}


def build_crossmap_graph(db: Session) -> nx.DiGraph:
    G = nx.DiGraph()
    controls = db.query(Control).all()

    for control in controls:
        G.add_node(control.control_id, framework=control.framework,
                   title=control.title, severity=control.severity_band,
                   category=control.category)

    for control in controls:
        if not control.cross_maps:
            continue
        for target_framework, target_ids in control.cross_maps.items():
            for target_id in target_ids:
                if not G.has_node(target_id):
                    continue
                # Determine relationship type
                src_fw  = control.framework
                tgt_fw  = target_framework

                # Known conflicts
                if (control.control_id == "DPDP-010" and target_id == "GDPR-ART17"):
                    rel = "conflict"
                elif (control.control_id == "GDPR-ART17" and "DPDP" in target_id):
                    rel = "conflict"
                # Subset relationships
                elif src_fw == "SOC2" and tgt_fw in ("DPDP", "GDPR"):
                    rel = "subset"
                elif src_fw in ("DPDP", "GDPR") and tgt_fw == "SOC2":
                    rel = "overlap"
                # Equivalent across DPDP/GDPR
                elif src_fw in ("DPDP", "GDPR") and tgt_fw in ("DPDP", "GDPR"):
                    rel = "equivalent"
                else:
                    rel = "overlap"

                G.add_edge(control.control_id, target_id, relationship=rel)

    return G


def get_control_mappings(control_id: str, db: Session) -> dict:
    G = build_crossmap_graph(db)

    if not G.has_node(control_id):
        return {"control_id": control_id, "mappings": [], "evidence_saving": []}

    node_data = G.nodes[control_id]
    mappings  = []

    for _, target, edge_data in G.out_edges(control_id, data=True):
        target_data = G.nodes[target]
        mappings.append({
            "target_control_id": target,
            "target_framework":  target_data.get("framework", ""),
            "target_title":      target_data.get("title", ""),
            "target_severity":   target_data.get("severity", ""),
            "relationship":      edge_data.get("relationship", "overlap"),
            "relationship_label": RELATIONSHIP_TYPES.get(edge_data.get("relationship", "overlap"), ""),
        })

    # Evidence saving — controls that share equivalent/overlap mappings
    evidence_saving = []
    equivalent_maps = [m for m in mappings if m["relationship"] in ("equivalent", "overlap")]
    if equivalent_maps:
        frameworks = list({m["target_framework"] for m in equivalent_maps})
        frameworks.append(node_data.get("framework", ""))
        evidence_saving.append({
            "message": f"Evidence for {control_id} may satisfy controls in: {', '.join(set(frameworks))}",
            "controls": [m["target_control_id"] for m in equivalent_maps],
        })

    return {
        "control_id":    control_id,
        "framework":     node_data.get("framework", ""),
        "title":         node_data.get("title", ""),
        "mappings":      mappings,
        "evidence_saving": evidence_saving,
    }


def get_full_matrix(db: Session) -> dict:
    G = build_crossmap_graph(db)
    controls = db.query(Control).all()

    matrix = []
    for control in controls:
        if not G.has_node(control.control_id):
            continue
        out_edges = list(G.out_edges(control.control_id, data=True))
        if not out_edges:
            continue
        mappings = []
        for _, target, edge_data in out_edges:
            target_data = G.nodes.get(target, {})
            mappings.append({
                "target_control_id": target,
                "target_framework":  target_data.get("framework", ""),
                "target_title":      target_data.get("title", ""),
                "relationship":      edge_data.get("relationship", "overlap"),
            })
        matrix.append({
            "control_id": control.control_id,
            "framework":  control.framework,
            "title":      control.title,
            "category":   control.category,
            "severity":   control.severity_band,
            "mappings":   mappings,
        })

    # Stats
    total_edges     = G.number_of_edges()
    equivalent_count = sum(1 for _, _, d in G.edges(data=True) if d.get("relationship") == "equivalent")
    conflict_count   = sum(1 for _, _, d in G.edges(data=True) if d.get("relationship") == "conflict")

    return {
        "total_controls": len(controls),
        "total_mappings": total_edges,
        "equivalent":     equivalent_count,
        "conflicts":      conflict_count,
        "matrix":         matrix,
    }

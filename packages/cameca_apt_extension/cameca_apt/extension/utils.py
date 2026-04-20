from collections.abc import Iterator

from cameca_apt.extension.models import AnalysisTreeNode


def iterate_analysis_tree(node: AnalysisTreeNode) -> Iterator[AnalysisTreeNode]:
    yield node
    for child in node.children:
        yield from iterate_analysis_tree(child)


def find_node_by_id(root: AnalysisTreeNode, node_id: str) -> AnalysisTreeNode | None:
    """Returns the node with the given ID under the provided root node, or None if not found."""
    for node in iterate_analysis_tree(root):
        if node.id == node_id:
            return node
    return None


def mass_spectrum_node(current_node: AnalysisTreeNode) -> AnalysisTreeNode | None:
    return next(
        (
            child
            for child in current_node.ion_data_owner.children
            if child.type_id == "MassSpectrumNode"
        ),
        None,
    )

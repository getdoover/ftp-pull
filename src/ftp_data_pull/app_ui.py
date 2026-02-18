"""
Dynamic UI construction for the FTP Data Pull processor.

The UI is built at runtime based on the column mappings in the config,
so each mapped tag gets its own variable in the Doover dashboard.
"""

from pydoover import ui


def build_ui_elements(column_mappings):
    """
    Build UI elements from the configured column mappings.

    Returns a tuple of UI elements suitable for ui_manager.set_children().
    """
    elements = [
        ui.ConnectionInfo(
            "connectionInfo",
            connection_type=ui.ConnectionType.periodic,
            connection_period=30 * 60,
            next_connection=30 * 60,
            allowed_misses=6,
        ),
        ui.TextVariable("ftp_status", "FTP Status"),
        ui.DateTimeVariable("last_fetch", "Last Successful Fetch"),
        ui.NumericVariable("rows_processed", "Rows Processed (last fetch)", precision=0),
    ]

    for mapping in column_mappings:
        tag_name = mapping.get("tag_name", "")
        data_type = mapping.get("data_type", "number")
        unit = mapping.get("unit", "")
        precision = mapping.get("precision", 2)

        if not tag_name:
            continue

        display_name = tag_name.replace("_", " ").title()
        if unit:
            display_name = f"{display_name} ({unit})"

        if data_type == "boolean":
            elements.append(ui.BooleanVariable(tag_name, display_name))
        elif data_type == "string":
            elements.append(ui.TextVariable(tag_name, display_name))
        else:
            elements.append(
                ui.NumericVariable(tag_name, display_name, precision=precision)
            )

    return tuple(elements)

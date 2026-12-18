VISION_SCHEMA = {
    "type": "object",
    "properties": {
        "page_type": {"type": "string"},
        "summary": {"type": "string"},
        "viewport": {
            "type": "object",
            "properties": {
                "width": {"type": "integer"},
                "height": {"type": "integer"},
            },
            "required": ["width", "height"],
        },
        "theme": {
            "type": "object",
            "properties": {
                "mode": {"type": "string"},
                "background": {"type": "string"},
                "surface": {"type": "string"},
                "primary": {"type": "string"},
                "secondary": {"type": "string"},
                "text": {"type": "string"},
                "muted_text": {"type": "string"},
            },
            "required": ["mode", "background", "primary", "text"],
        },
        "components": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "type": {"type": "string"},
                    "position": {"type": "string"},
                    "bbox_pct": {
                        "type": "object",
                        "properties": {
                            "x": {"type": "number"},
                            "y": {"type": "number"},
                            "w": {"type": "number"},
                            "h": {"type": "number"},
                        },
                    },
                    "text_samples": {"type": "array", "items": {"type": "string"}},
                    "visual_notes": {"type": "string"},
                },
                "required": ["id", "type", "position"],
            },
        },
    },
    "required": ["page_type", "theme", "components"],
}

LAYOUT_SCHEMA = {
    "type": "object",
    "properties": {
        "layout_type": {"type": "string"},
        "columns": {"type": "integer"},
        "has_navbar": {"type": "boolean"},
        "has_sidebar": {"type": "boolean"},
        "sidebar_position": {"type": "string"},
        "has_footer": {"type": "boolean"},
        "sections": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "layout_mode": {"type": "string"},
                    "columns_desktop": {"type": "integer"},
                    "columns_tablet": {"type": "integer"},
                    "columns_mobile": {"type": "integer"},
                    "alignment": {"type": "string"},
                    "gap": {"type": "string"},
                    "children_ids": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["name", "layout_mode"],
            },
        },
        "responsive_notes": {"type": "string"},
    },
    "required": ["layout_type", "columns", "sections"],
}

STYLE_TOKENS_SCHEMA = {
    "type": "object",
    "properties": {
        "colors": {
            "type": "object",
            "properties": {
                "background": {"type": "string"},
                "surface": {"type": "string"},
                "surface_elevated": {"type": "string"},
                "primary": {"type": "string"},
                "secondary": {"type": "string"},
                "text": {"type": "string"},
                "text_muted": {"type": "string"},
                "border": {"type": "string"},
            },
            "required": ["background", "surface", "primary", "text"],
        },
        "typography": {
            "type": "object",
            "properties": {
                "font_family": {"type": "string"},
                "heading_size": {"type": "string"},
                "subheading_size": {"type": "string"},
                "body_size": {"type": "string"},
                "font_weights": {"type": "array", "items": {"type": "string"}},
            },
        },
        "spacing": {
            "type": "object",
            "properties": {
                "container_padding": {"type": "string"},
                "section_gap": {"type": "string"},
                "card_padding": {"type": "string"},
                "grid_gap": {"type": "string"},
            },
        },
        "radii": {
            "type": "object",
            "properties": {
                "card": {"type": "string"},
                "button": {"type": "string"},
                "input": {"type": "string"},
            },
        },
        "shadows": {
            "type": "object",
            "properties": {
                "card": {"type": "string"},
                "button": {"type": "string"},
            },
        },
        "button_style": {"type": "string"},
        "card_style": {"type": "string"},
    },
    "required": ["colors", "typography", "spacing", "radii"],
}

COMPONENT_TREE_SCHEMA = {
    "type": "object",
    "properties": {
        "root": {"type": "string"},
        "components": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "file_path": {"type": "string"},
                    "purpose": {"type": "string"},
                    "reusable": {"type": "boolean"},
                    "props": {"type": "array", "items": {"type": "string"}},
                    "children": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["name", "file_path", "purpose"],
            },
        },
    },
    "required": ["root", "components"],
}

ASSET_PLAN_SCHEMA = {
    "type": "object",
    "properties": {
        "assets": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "kind": {"type": "string"},
                    "region_description": {"type": "string"},
                    "recovered": {"type": "boolean"},
                    "replacement_strategy": {"type": "string"},
                    "lucide_icon": {"type": "string"},
                },
                "required": ["id", "kind", "recovered", "replacement_strategy"],
            },
        },
        "notes": {"type": "string"},
    },
    "required": ["assets", "notes"],
}

CODE_GEN_SCHEMA = {
    "type": "object",
    "properties": {
        "files": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string"},
                    "content": {"type": "string"},
                    "language": {"type": "string"},
                },
                "required": ["file_path", "content"],
            },
        },
        "summary": {"type": "string"},
    },
    "required": ["files", "summary"],
}

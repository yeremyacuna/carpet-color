"""Shared Color Fold swatches in display order."""

PALETTE = (
    ("Red", "Rojo", "#EF4444"), ("Coral", "Coral", "#FB7185"),
    ("Rose", "Rosa", "#F472B6"), ("Pink", "Fucsia", "#DB2777"),
    ("Berry", "Frambuesa", "#BE185D"), ("Wine", "Vino", "#881337"),
    ("Orange", "Naranja", "#F97316"), ("Amber", "Ámbar", "#F59E0B"),
    ("Gold", "Oro", "#EAB308"), ("Lemon", "Limón", "#FDE047"),
    ("Lime", "Lima", "#84CC16"), ("Green", "Verde", "#22C55E"),
    ("Forest", "Bosque", "#15803D"), ("Mint", "Menta", "#6EE7B7"),
    ("Teal", "Turquesa", "#14B8A6"), ("Cyan", "Cian", "#06B6D4"),
    ("Sky", "Cielo", "#0EA5E9"), ("Blue", "Azul", "#3B82F6"),
    ("Ocean", "Océano", "#1D4ED8"), ("Indigo", "Índigo", "#6366F1"),
    ("Violet", "Violeta", "#8B5CF6"), ("Lilac", "Lila", "#C4B5FD"),
    ("Purple", "Púrpura", "#9333EA"), ("Plum", "Ciruela", "#701A75"),
    ("Sand", "Arena", "#D6B99C"), ("Cocoa", "Cacao", "#92400E"),
    ("White", "Blanco", "#F8FAFC"), ("Silver", "Plata", "#CBD5E1"),
    ("Slate", "Pizarra", "#64748B"), ("Navy", "Marino", "#0B1437"),
)
MENU_COLORS = (0, 11, 2, 6, 7, 14, 17, 20, 29)

# Keep the original indices stable for already registered Explorer commands.
SWATCHES = (
    *[PALETTE[i] for i in (5, 4, 0, 1, 6, 7)],
    ("Golden", "Dorado", "#D4AF37"), PALETTE[8], PALETTE[9], PALETTE[24], PALETTE[25],
    ("Bronze", "Bronce", "#CD7F32"),
    *[PALETTE[i] for i in (10, 13, 11, 12, 14, 15)],
    *[PALETTE[i] for i in (16, 17, 18, 29, 19, 20)],
    *[PALETTE[i] for i in (21, 22, 23, 3, 2)],
    ("Magenta", "Magenta", "#FF00FF"),
    PALETTE[26], PALETTE[27], ("Gray", "Gris", "#808080"), PALETTE[28],
    ("Charcoal", "Carbón", "#303030"), ("Black", "Negro", "#000000"),
)

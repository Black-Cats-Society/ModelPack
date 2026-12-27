"""Compact grouped toolbox and monochrome modelling pictograms."""
from PySide6 import QtCore,QtGui,QtWidgets,QtSvg

PALETTE_BUTTON_SIZE = 48


def style_palette_button(button):
    button.setIconSize(QtCore.QSize(30, 30))
    button.setFixedSize(PALETTE_BUTTON_SIZE, PALETTE_BUTTON_SIZE)
    button.setStyleSheet("QPushButton, QToolButton { min-height: 46px; max-height: 46px; padding: 0; }")
    button.setFocusPolicy(QtCore.Qt.NoFocus)


GROUPS={
 'Mesh':('Combine','Separate','Detach Faces','Extract Faces','Mirror Cut','Mirror Dup','Symmetry Edit','LP Maker','Retop','Boolean','Nonplanar','Clean History','Check Normals','ReNamer','Duplicator'),
 'Edges':('Bevel','UnBevel','Clone Slide','Slide Bevel','Select','Auto Merge','Edge Flow','Crease','ReSegments','Reset Tube','Make Planar','Circulize'),
 'Curves':('Control Curve','Curve Mesh','Pencil Curve','Curve Editor','Intersect Curve'),
 'Surface':('Fast Draft','Plane Deform','Offset','Quad Dome','Lattice','Floater','Floater Fit','Floater Pattern','Weld Floater')}
# hue, checked tint (17% over #2f3135), checked hover tint (24%), hover border (55% over #3a3c41)
SECTION_COLORS={
 'Mesh':('#5cc785','#374b43','#3a5548','#4d8866'),
 'Edges':('#e2685d','#4d3a3c','#5a3e3f','#965450'),
 'Curves':('#5c9ef0','#374455','#3a4b62','#4d72a1'),
 'Surface':('#ea9a4c','#4f4339','#5c4a3b','#9b7047')}
def settings_icon():
    return icon('_settings')


# Vector paths extracted from the edited icon sheet, plus the settings glyph.
PATHS = {
 'Spline Array': '<path d="M3 18C3 3 21 21 21 6M1 17h5v5H1zM10 10h4v4h-4zM18 2h5v5h-5z"/>',
 'Radial Array': '<circle cx="12" cy="12" r="1.5"/><path d="M9 2h6v5H9zM9 17h6v5H9zM2 9h5v6H2zM17 9h5v6h-5z"/>',
 'Duplicator': '<path d="M2 8h5v8H2zM10 8h4v8h-4zM17 8h5v8h-5zM3 4h18m-3-2 3 2-3 2"/>',
 'Weld Floater': '<path d="M3 2v19h19M3 6Q3 21 18 21M3 11Q5 19 13 21"/>',
    'Symmetry Edit': '<path d="M12 2v20" stroke-dasharray="2 2"/><path d="M9 7 4 12l5 5m6-10 5 5-5 5M4 12h16"/><circle cx="4" cy="12" r="2" fill="currentColor"/><circle cx="20" cy="12" r="2" fill="currentColor"/>',
    'Boolean': '<circle cx="9" cy="12" r="5.5"/><circle cx="15" cy="12" r="5.5" fill="currentColor" fill-opacity=".20"/>',
    'Boolean Union': '<path d="M12 6a6 6 0 1 0 0 12 6 6 0 1 0 0-12Z" fill="currentColor" fill-opacity=".22"/><path d="M12 9v6m-3-3h6"/>',
    'Boolean Difference': '<path d="M12 6a6 6 0 1 0 0 12 6 6 0 0 1 0-12Z" fill="currentColor" fill-opacity=".22"/><path d="M14 12h6m-8-6a6 6 0 0 1 0 12" stroke-dasharray="2 2"/>',
    'Circulize': '<circle cx="12" cy="12" r="8" stroke-dasharray="3 2"/><circle cx="12" cy="12" r="5"/>',
    'Retop Полигоны': '<g transform="scale(.8) translate(-31 -60)"><polygon points="39.483227,60.568514 60.441022,70.090964 52.516773,89.431486 31.558978,79.909036" fill="#00a8ed" fill-opacity="0.32" stroke="#c69c6d" stroke-width="2.25" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Retop Snap LP': '<g transform="scale(.8) translate(-273 -402)"><path d="M276.75 425.75 C281.75 419.5 294.25 419.5 299.25 425.75 M288 405.75 L288 417 M284.25 413.25 L288 417 L291.75 413.25" fill="none" stroke="#d7a47c" stroke-width="1.875" stroke-linecap="round" stroke-linejoin="round" /><circle cx="288" cy="422" r="2.5" fill="#d7a47c" stroke="#ed1c24" stroke-width="1.875" stroke-linecap="round" stroke-linejoin="round" /><circle cx="278" cy="409.5" r="1.25" fill="none" stroke="#d7a47c" stroke-width="1.875" stroke-linecap="round" stroke-linejoin="round" /><circle cx="298" cy="409.5" r="1.25" fill="none" stroke="#d7a47c" stroke-width="1.875" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Retop Сдвинуть': '<g transform="scale(.8) translate(-273 -345)"><path d="M278 366.25 L286.75 355 L298 367.5 M291.994461 352.5 L300.744461 352.5 M296.994461 348.75 L300.744461 352.5 L296.994461 356.25" fill="none" stroke="#d7a47c" stroke-width="1.875" stroke-linecap="round" stroke-linejoin="round" /><circle cx="278" cy="366.25" r="1.875" fill="none" stroke="#d7a47c" stroke-width="1.875" stroke-linecap="round" stroke-linejoin="round" /><circle cx="298" cy="367.5" r="1.875" fill="none" stroke="#d7a47c" stroke-width="1.875" stroke-linecap="round" stroke-linejoin="round" /><circle cx="286.75" cy="355" r="2.5" fill="#d7a47c" stroke="#ed1c24" stroke-width="1.875" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Retop Pause': '<g transform="scale(.8) translate(-361 -499)"><path d="M371 505.25 L371 522.75 M381 505.25 L381 522.75" fill="none" stroke="#d7a47c" stroke-width="3.75" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Retop Resume': '<g transform="scale(.8) translate(-31 -402)"><polygon points="41,408.25 54.75,417 41,425.75" fill="#d7a47c" fill-opacity="0.32" stroke="#d7a47c" stroke-width="2.25" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Retop Reset': '<path d="M5 10a7 7 0 1 1 1 7M5 5v5h5" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>',
    'Retop Select Vertices': '<g fill="currentColor" stroke="none"><circle cx="4" cy="4" r="2.2"/><circle cx="20" cy="4" r="2.2"/><circle cx="20" cy="20" r="2.2"/><circle cx="4" cy="20" r="2.2"/></g>',
    'Retop Select Faces': '<rect x="4" y="4" width="16" height="16" fill="#00a8ed" fill-opacity=".45" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/>',
    'Retop Select Edges': '<rect x="4" y="4" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/>',
    'Retop Clear Selection': '<path d="m18 3-6.5 9.5m-2.6-.7 5.2 3.2-2.3 6H4l4.9-9.2Zm-1.6 3.2 5.5 3.2m-3.1-1.8-2.5 4.6" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>',
    'Retop Triangle': '<g transform="scale(.8) translate(-31 -499)"><polygon points="46,502.75 57.25,524 34.75,524" fill="#f0a456" fill-opacity="0.28" stroke="#c69c6d" stroke-width="2.25" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Retop N-gon': '<g transform="scale(.8) translate(-196 -499)"><polygon points="207.25,502.75 218.5,505.25 223.5,515.25 216,525.25 204.75,524 199.75,514" fill="#b68af1" fill-opacity="0.28" stroke="#c69c6d" stroke-width="2.25" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Retop Узлы': '<g transform="scale(.8) translate(-273 -60)"><polygon points="276.75,66.25 298,63.75 295.5,83.75 279.25,86.25" fill="none" stroke="#d7a47c" stroke-width="1.875" stroke-linecap="round" stroke-linejoin="round" /><path d="M298 63.75 L279.25 86.25" fill="none" stroke="#d7a47c" stroke-width="1.875" stroke-linecap="round" stroke-linejoin="round" opacity="0.65" /><path d="M276.75 66.25 L276.875 66.25 M298 63.75 L298.125 63.75 M295.5 83.75 L295.625 83.75 M279.25 86.25 L279.375 86.25" fill="none" stroke="#d7a47c" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Retop Штрихи': '<g transform="scale(.8) translate(-31 -117)"><path d="M32.675855 118.883614 C36.006892 127.211205 34.341373 137.204313 37.67241 145.531904 M44.334482 117.218096 C47.665518 125.545687 46 135.538795 47.665518 145.531904 M57.658627 117.218096 C59.324145 125.545687 57.658627 135.538795 57.658627 143.866386" fill="none" stroke="#a67c52" stroke-width="1.875" stroke-linecap="round" stroke-linejoin="round" opacity="0.65" /><path d="M31.010337 125.545687 C41.003446 127.211205 50.996554 125.545687 60.989663 122.214651 M32.675855 137.204313 C42.668964 138.869831 52.662072 137.204313 60.989663 133.873277" fill="none" stroke="#ed1c24" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Retop Заполнить': '<g transform="scale(.8) translate(-273 -117)"><path d="M273.218096 117.218096 L302.781904 117.218096 L302.781904 146.781904 L273.218096 146.781904 Z M281.430265 117.218096 L281.430265 146.781904 M294.569735 117.218096 L294.569735 146.781904 M273.218096 125.430265 L302.781904 125.430265 M273.218096 138.569735 L302.781904 138.569735" fill="none" stroke="#826952" stroke-width="1.875" stroke-linecap="round" stroke-linejoin="round" /><rect x="281.430265" y="125.430265" width="13.13947" height="13.13947" fill="#ed1c24" stroke="#826952" stroke-width="1.875" stroke-linecap="round" stroke-linejoin="round" opacity="0.65" /></g>',
    'Retop Разрезать': '<g transform="scale(.8) translate(-31 -174)"><polygon points="30.392181,176.755556 60.128687,173.257144 56.630274,201.244444 33.890593,204.742856" fill="none" stroke="#d7a47c" stroke-width="1.875" stroke-linecap="round" stroke-linejoin="round" /><line x1="33.445628" y1="193.545839" x2="57.772885" y2="182.726612" fill="none" stroke="#ed1c24" stroke-width="3.25" stroke-linecap="round" stroke-linejoin="round" /><ellipse cx="32.55555" cy="193.944319" rx="2.623809" ry="2.767187" fill="#d7a47c" stroke="#ed1c24" stroke-width="1.875" stroke-linecap="round" stroke-linejoin="round" /><ellipse cx="58.768193" cy="182.734401" rx="2.623809" ry="2.767187" fill="#d7a47c" stroke="#ed1c24" stroke-width="1.875" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Retop Смарт ретопо': '<g transform="scale(.8) translate(-273 -174)"><path d="M273.815502 176.207884 C277.134756 184.506019 277.498233 193.248188 277.317396 202.761915" fill="none" stroke="#ed1c24" stroke-width="1.875" stroke-linecap="round" stroke-linejoin="round" /><path d="M286.308121 176.751291 C289.627375 185.049425 289.510415 193.626262 288.752144 202.761915" fill="none" stroke="#ed1c24" stroke-width="1.875" stroke-linecap="round" stroke-linejoin="round" /><path d="M298.654288 173.998506 C301.615994 182.719905 301.865564 192.350389 300.563486 200.225259" fill="none" stroke="#ed1c24" stroke-width="1.875" stroke-linecap="round" stroke-linejoin="round" /><path d="M274.415434 176.207884 C284.080306 177.574621 288.403637 177.02487 298.654288 173.998506 M277.498233 202.761915 C287.455995 204.421542 292.576806 203.544513 300.874941 200.225259" fill="none" stroke="#c69c6d" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Retop Двигать пером': '<g transform="scale(.8) translate(-31 -231)"><path d="M31.74452 242.985401 L53.865348 236.215098 L49.513849 257.821057 L31.558978 262.982741 Z M31.923596 251.217788 L51.689598 245.612005 M41.225072 240.388489 L41.968617 260.008558" fill="none" stroke="#d7a47c" stroke-width="1.875" stroke-linecap="round" stroke-linejoin="round" opacity="0.65" /><circle cx="53.351392" cy="237.063841" r="7.435456" fill="none" stroke="#ed1c24" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" /><circle cx="53.351392" cy="237.063841" r="1.487091" fill="#ed1c24" stroke="#d7a47c" stroke-width="1.875" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Retop Коллапс': '<g transform="scale(.8) translate(-273 -231)"><polygon points="286.801339,237.264544 288.947811,237.011138 298.249189,258.550618 279.646433,261.422549" fill="none" stroke="#d7a47c" stroke-width="1.875" stroke-linecap="round" stroke-linejoin="round" /><ellipse cx="287.905267" cy="237.612716" rx="2.861962" ry="2.871931" fill="#d7a47c" stroke="#ed1c24" stroke-width="1.875" stroke-linecap="round" stroke-linejoin="round" /><path d="M294.726974 236.92044 L303.762095 236.202458 M299.019917 232.612544 L294.726974 236.92044 L299.019917 239.792371" fill="none" stroke="#d7a47c" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" /><path d="M281.005955 237.865523 L272.033914 239.153668 M276.992194 242.436435 L281.005955 237.865523 L276.541122 235.27089" fill="none" stroke="#d7a47c" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Retop Удалить': '<g transform="scale(.8) translate(-31 -288)"><polygon points="31.010337,290.920053 59.739663,287.468639 56.359742,315.079947 34.390258,318.531361" fill="none" stroke="#d7a47c" stroke-width="1.875" stroke-linecap="round" stroke-linejoin="round" opacity="0.65" /><path d="M38.249209 295.878118 L52.500791 308.893544 M51.747912 295.109313 L39.002088 309.662349" fill="none" stroke="#ed1c24" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Retop Скользить': '<g transform="scale(.8) translate(-273 -288)"><polygon points="273.76736,292.289477 302.370202,289.044156 299.005161,315.00672 277.1324,318.252041" fill="none" stroke="#d7a47c" stroke-width="1.875" stroke-linecap="round" stroke-linejoin="round" /><path d="M278.7309 305.23938 L296.397361 302.399725 M283.77846 300.371399 L278.7309 305.23938 L283.77846 308.484701 M292.359101 299.013953 L297.406662 302.259273 L292.359101 307.127254" fill="none" stroke="#d7a47c" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" /><line x1="288.590987" y1="293.452328" x2="287.779291" y2="313.845406" fill="none" stroke="#ed1c24" stroke-width="1.875" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Retop Отверстия': (
        '<path stroke="#a6b0ba" opacity=".6" d="M4 4h16v16H4zM4 4l4 4m12-4-4 4M4 20l4-4m12 4-4-4"/>'
        '<path stroke="currentColor" stroke-width="1.75" d="M10 7h4l3 3v4l-3 3h-4l-3-3v-4z"/>'
    ),
    'Retop': '<path d="M3 7 9 3l12 4-2 11-7 3-9-5zM3 7l8 4 10-4M3 16l8-5 8 7M11 11l1 10"/><circle cx="11" cy="11" r="1.5" fill="currentColor"/>',
    'Region': (
        '<path stroke="#a6b0ba" opacity=".6" d="M4 4h16v16H4zM9.33 4v16m5.34-16v16M4 9.33h16M4 14.67h16"/>'
        '<path fill="currentColor" stroke-width="1.3" d="M9.33 9.33h5.34v5.34H9.33z"/>'
    ),
    'Path': (
        '<path stroke="#a6b0ba" opacity=".6" d="M4 4h16v16H4zM12 4v16M4 12h16"/>'
        '<path stroke-width="1.85" d="M4 20v-8h8V4h8"/>'
        '<circle cx="4" cy="20" r="1.65" fill="currentColor" stroke="none"/>'
        '<circle cx="20" cy="4" r="1.65" fill="currentColor" stroke="none"/>'
    ),
    'Grow': (
        '<path fill="currentColor" fill-opacity=".72" stroke="none" d="M4 3h9v5H4zM4 9.5h9v5H4zM4 16h9v5H4z"/>'
        '<path stroke-width="1.5" d="M18 9V4m-2 2 2-2 2 2m-2 9v5m-2-2 2 2 2-2"/>'
    ),
    'Shrink': (
        '<path stroke="#a6b0ba" opacity=".6" stroke-width="1.25" d="M4 3h9v5H4zM4 16h9v5H4z"/>'
        '<path fill="currentColor" fill-opacity=".84" stroke="none" d="M4 9.5h9v5H4z"/>'
        '<path stroke-width="1.5" d="M18 4v5m-2-2 2 2 2-2m-2 13v-5m-2 2 2-2 2 2"/>'
    ),
    'Along Loop': (
        '<path stroke="#a6b0ba" opacity=".34" stroke-width=".78" d="M3 4h18v16H3zM7.5 4v16m9-16v16M3 12h18"/>'
        '<path stroke-width="1.85" d="M3 4v16m9-16v16m9-16v16"/>'
    ),
    'Across Ring': (
        '<path stroke="#a6b0ba" opacity=".34" stroke-width=".78" d="M4 3h16v18H4zM4 7.5h16m-16 9h16M12 3v18"/>'
        '<path stroke-width="1.85" d="M4 3h16M4 12h16M4 21h16"/>'
    ),
    'By Angle': (
        '<path stroke-width="1.75" d="M17 5 5 19h15"/>'
        '<path d="M10.2 12.9a8 8 0 0 1 2.8 6.1"/>'
    ),
    '_grid_view': ''.join(f'<rect x="{x}" y="{y}" width="7" height="7" rx="1.5" stroke-width="1.9"/>' for x in (3,14) for y in (3,14)),
    '_settings': '<path d="M12 2v3m0 14v3M2 12h3m14 0h3M5 5l2 2m10 10 2 2M5 19l2-2M17 7l2-2"/><circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2.5"/>',
    '_update': '<path d="M19 7a9 9 0 1 0 2 7" stroke-width="2.6"/><path d="m19.8 2 .9 6.6-6.6-.9z" fill="currentColor" stroke="none"/>',
    '_window_mode': '<rect x="3.5" y="4.5" width="17" height="15" rx="2" stroke-width="2.6"/><path d="M10 5v14" stroke-width="2.6"/>',
'Check Normals': '<path d="m3 17 7-5 5 4 6-4M10 12V3m-3 3 3-3 3 3m2 10v-5m-2 2 2-2 2 2"/>',
'Clean History': '<path d="M5 5h14v16H5zM3 3h18M9 8v9m6-9v9"/>',
'Crease': '<path d="M2.5 8.5 4.5 17 8.5 21h7l4-4 2-8.5M7 11.5 8.5 21m8.5-9.5L15.5 21"/><path d="M4.5 5.5 21.5 8.5M15 3.5l-8 8" stroke-width="0.8" opacity=".55"/><path d="M2.5 8.5 4.5 5.5 9 3.5h6l4.5 2 2 3-4.5 3H7Z" stroke-width="2.4"/>',
'Make Planar': '<path d="M2 17h20M5 4v9m7-9v9m7-9v9M3 11l2 2 2-2m3 0 2 2 2-2m3 0 2 2 2-2"/>',
'ReNamer': '<path d="M4 20h4L19 9l-4-4L4 16zM13 7l4 4"/><path d="M13 20h8" opacity=".65"/>',
'Nonplanar': '<path d="M3 15 7 7 21 4 17 15 3 15m0 0 18-11"/><path d="m3 19 6 1 7-1 5-2" opacity=".65"/>',
'Curve Editor': '<path d="M3 19C4 3 20 21 21 5M2 18h3v3H2zM19 3h3v3h-3z"/>',
'Intersect Curve': '<path d="M3 4l18 16M3 20L21 4M12 3v18"/>',
'Floater Pattern': '<path d="M3 3h5v5H3zM16 3h5v5h-5zM3 16h5v5H3zM16 16h5v5h-5zM9 12h6m-3-3v6"/>',

    "Curve Mesh": '<path d="M2 7Q12 1 22 7v10Q12 11 2 17zM2 12q10-6 20 0M9 4v10m6-10v10"/>',
    'Combine': '<g transform="translate(12 12) scale(0.668693) translate(-48.8 -62.7465)"><path d="M41.8 62.8 L47.4 62.8 M44.6 60 L47.4 62.8 L44.6 65.6 M55.8 62.8 L50.2 62.8 M53 60 L50.2 62.8 L53 65.6" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><path d="M34.8 52.893 L39 52.893 C39.773 52.893 40.4 53.995 40.4 55.356 L40.4 70.137 C40.4 71.497 39.773 72.6 39 72.6 L34.8 72.6 C34.027 72.6 33.4 71.497 33.4 70.137 L33.4 55.356 C33.4 53.995 34.027 52.893 34.8 52.893 Z" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><path d="M58.6 52.893 L62.8 52.893 C63.573 52.893 64.2 53.995 64.2 55.356 L64.2 70.137 C64.2 71.497 63.573 72.6 62.8 72.6 L58.6 72.6 C57.827 72.6 57.2 71.497 57.2 70.137 L57.2 55.356 C57.2 53.995 57.827 52.893 58.6 52.893 Z" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Separate': '<g transform="translate(12 12) scale(0.559583) translate(-242.721 -62.7465)"><line x1="229.714" y1="63" x2="224.114" y2="63" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><polyline points="226.914,65.8 224.114,63 226.914,60.2" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><line x1="255.729" y1="63" x2="261.329" y2="63" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><polyline points="258.529,65.8 261.329,63 258.529,60.2" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><path d="M234.015 52.893 L238.215 52.893 C238.988 52.893 239.615 53.995 239.615 55.356 L239.615 70.137 C239.615 71.497 238.988 72.6 238.215 72.6 L234.015 72.6 C233.242 72.6 232.615 71.497 232.615 70.137 L232.615 55.356 C232.615 53.995 233.242 52.893 234.015 52.893 Z" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><path d="M247.373 52.893 L251.573 52.893 C252.346 52.893 252.973 53.995 252.973 55.356 L252.973 70.137 C252.973 71.497 252.346 72.6 251.573 72.6 L247.373 72.6 C246.599 72.6 245.973 71.497 245.973 70.137 L245.973 55.356 C245.973 53.995 246.599 52.893 247.373 52.893 Z" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Extract Faces': '<g transform="translate(12 12) scale(0.714286) translate(-432.319 -64.7935)"><path d="M434.243 74.789 L419.4 68.786 L431.156 60.357 C431.398 60.184 431.713 60.151 431.985 60.272 L446.331 66.604 L435.048 74.693 C434.814 74.861 434.51 74.897 434.243 74.789 Z" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" /><path d="M433.698 70.389 L418.854 64.386 L430.61 55.957 C430.852 55.784 431.167 55.751 431.439 55.872 L445.785 62.204 L434.502 70.293 C434.268 70.461 433.965 70.497 433.698 70.389 Z" fill="#2f3135" stroke="#2f3135" stroke-width="5" /><path d="M434.243 70.389 L419.4 64.386 L431.156 55.957 C431.398 55.784 431.713 55.751 431.985 55.872 L446.331 62.204 L435.048 70.293 C434.814 70.461 434.51 70.497 434.243 70.389 Z" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Detach Faces': '<g transform="translate(12 12) scale(0.664168) translate(-629.696 -62.8114)"><path d="M630.06 68.676 L615.216 62.673 L626.972 54.244 C627.214 54.071 627.529 54.038 627.801 54.158 L642.147 60.49 L630.864 68.58 C630.63 68.748 630.327 68.784 630.06 68.676 Z" fill="#2f3135" stroke="#2f3135" stroke-width="5" /><path d="M630.605 68.676 L615.762 62.673 L627.518 54.244 C627.76 54.071 628.075 54.038 628.347 54.158 L642.693 60.49 L631.41 68.58 C631.176 68.748 630.872 68.784 630.605 68.676 Z" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" /><line x1="614.963" y1="66.165" x2="617.768" y2="67.328" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" /><line x1="620.711" y1="68.655" x2="623.516" y2="69.819" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" /><line x1="626.473" y1="71.083" x2="629.401" y2="72.164" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" /><line x1="644.307" y1="63.643" x2="641.972" y2="65.287" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" /><line x1="639.393" y1="67.336" x2="637.071" y2="68.944" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" /><line x1="634.549" y1="70.882" x2="633.047" y2="71.923" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Mirror Cut': '<g transform="translate(12 12) scale(0.714286) translate(-48.8 -122)"><path d="M44.6 112 L37.67 112 C36.858 112 36.2 112.658 36.2 113.47 L36.2 130.13 C36.2 130.942 36.858 131.6 37.67 131.6 L44.6 131.6" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><path d="M53 112 L59.93 112 C60.742 112 61.4 112.658 61.4 113.47 L61.4 130.13 C61.4 130.942 60.742 131.6 59.93 131.6 L53 131.6" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><line x1="48.8" y1="108" x2="48.8" y2="136" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="2.8 2.8" /></g>',
    'Mirror Dup': '<g transform="translate(12 12) scale(0.714286) translate(-241.8 -121.8)"><line x1="241.8" y1="107.8" x2="241.8" y2="135.8" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="2.8 2.8" /><path d="M229.2 112 L236.2 112 C236.973 112 237.6 112.627 237.6 113.4 L237.6 130.2 C237.6 130.973 236.973 131.6 236.2 131.6 L229.2 131.6 C228.427 131.6 227.8 130.973 227.8 130.2 L227.8 113.4 C227.8 112.627 228.427 112 229.2 112 Z" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><path d="M247.4 112 L254.4 112 C255.173 112 255.8 112.627 255.8 113.4 L255.8 130.2 C255.8 130.973 255.173 131.6 254.4 131.6 L247.4 131.6 C246.627 131.6 246 130.973 246 130.2 L246 113.4 C246 112.627 246.627 112 247.4 112 Z" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Bevel': '<g transform="translate(12 12) scale(0.714286) translate(-49.509 -218.473)"><path d="M39.696 209.829 L49.5 204.382 L59.304 209.829 C61.03 210.788 62.1 212.607 62.1 214.581 L62.1 226.782 L49.5 232.382 L36.9 226.782 L36.9 214.581 C36.9 212.607 37.97 210.788 39.696 209.829 Z M49.418 214.652 L49.5 232.382" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" /><line x1="36.902" y1="214.423" x2="48.904" y2="219.303" fill="none" stroke="currentColor" stroke-width="2.8" stroke-miterlimit="10" /><line x1="49.99" y1="219.303" x2="62.1" y2="214.077" fill="none" stroke="currentColor" stroke-width="2.8" stroke-miterlimit="10" /><line x1="60.177" y1="209.829" x2="48.904" y2="214.882" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linejoin="round" /><line x1="49.99" y1="214.882" x2="38.546" y2="210.265" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linejoin="round" /></g>',
    'UnBevel': '<g transform="translate(12 12) scale(0.587684) translate(-242.728 -217.328)"><path d="M231.996 209.829 L241.8 204.382 L251.604 209.829 C253.33 210.788 254.4 212.607 254.4 214.581 L254.4 226.782 L241.8 232.382 L229.2 226.782 L229.2 214.581 C229.2 212.607 230.27 210.788 231.996 209.829 Z M241.718 214.652 L241.8 232.382" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" /><line x1="229.202" y1="214.423" x2="241.204" y2="219.303" fill="none" stroke="currentColor" stroke-width="2.8" stroke-miterlimit="10" /><line x1="242.29" y1="219.303" x2="254.4" y2="214.077" fill="none" stroke="currentColor" stroke-width="2.8" stroke-miterlimit="10" /><line x1="252.477" y1="209.829" x2="241.204" y2="214.882" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linejoin="round" /><line x1="242.29" y1="214.882" x2="230.846" y2="210.265" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linejoin="round" /><line x1="232.847" y1="201.618" x2="253.535" y2="233.066" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-miterlimit="10" /><line x1="230.212" y1="202.658" x2="250.9" y2="234.107" fill="none" stroke="#2f3135" stroke-width="2.8" stroke-linecap="round" stroke-miterlimit="10" /><line x1="235.451" y1="200.55" x2="256.139" y2="231.998" fill="none" stroke="#2f3135" stroke-width="2.8" stroke-linecap="round" stroke-miterlimit="10" /></g>',
    'Clone Slide': '<g transform="translate(12 12) scale(0.714286) translate(-436.39 -216.745)"><line x1="436.221" y1="204.382" x2="436.221" y2="229.582" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><line x1="427.8" y1="203.186" x2="427.8" y2="230.305" fill="none" stroke="currentColor" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round" /><line x1="440.08" y1="218" x2="445.68" y2="218" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><polyline points="442.88,220.8 445.68,218 442.88,215.2" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Slide Bevel': '<g transform="translate(12 12) scale(0.58651) translate(-629.401 -217.203)"><path d="M620.847 204.84 L620.847 230.04 M637.647 204.84 L637.647 230.04" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><line x1="629.226" y1="203.644" x2="629.226" y2="230.762" fill="none" stroke="currentColor" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round" /><line x1="641.506" y1="218.458" x2="647.106" y2="218.458" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><polyline points="644.306,221.258 647.106,218.458 644.306,215.658" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><line x1="617.296" y1="218.458" x2="611.696" y2="218.458" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><polyline points="614.496,215.658 611.696,218.458 614.496,221.258" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Hard Edges': '<g transform="translate(12 12) scale(0.714286) translate(-48.8 -276.888)"><path d="M36.2 269.8 L48.8 262.8 L61.4 269.8 L61.4 285.2 L48.8 290.8 L36.2 285.2 Z M36.2 269.8 L48.8 276.8 L61.4 269.8 M48.8 276.8 L48.8 290.8" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Edge Flow': '<g transform="translate(12 12) scale(0.712117) translate(-241.8 -276.8)"><path d="M227.8 269.8 C234.8 258.6 248.8 281 255.8 269.8 M227.8 276.8 C234.8 265.6 248.8 288 255.8 276.8 M227.8 283.8 C234.8 272.6 248.8 295 255.8 283.8" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Auto Merge': '<g transform="translate(12 12) scale(0.668693) translate(-434.8 -276.8)"><path d="M426.4 276.8 L433.4 276.8 M429.2 272.6 L433.4 276.8 L429.2 281 M443.2 276.8 L436.2 276.8 M440.4 272.6 L436.2 276.8 L440.4 281" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><circle cx="422.2" cy="276.8" r="2.8" fill="currentColor" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><circle cx="447.4" cy="276.8" r="2.8" fill="currentColor" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Select': '<g transform="translate(12 12) scale(0.714286) translate(-627.373 -276.757)"><polygon points="618,264.2 637.6,278.2 627.8,279.6 623.6,289.4" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'ReSegments': '<g transform="translate(12 12) scale(0.711681) translate(-48.7714 -372.129)"><path d="M34.8 384 L43.2 375.6 L50.2 367.2 L62.8 360.2 M35.359 376.151 L42.196 383.711 M43.346 368.157 L50.346 373.757 M54.4 361.6 L60 368.6" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Control Curve': '<g transform="translate(12 12) scale(0.668693) translate(-241.8 -372.8)"><path d="M229.2 384 C233.4 360.2 247.4 385.4 254.4 361.6" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><rect x="226.4" y="381.2" width="5.6" height="5.6" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><rect x="251.6" y="358.8" width="5.6" height="5.6" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><circle cx="241.8" cy="372.8" r="2.8" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Pencil Curve': '<g transform="translate(12 12) scale(0.626181) translate(-437.235 -372.737)"><path d="M430.259 376.577 L447.059 359.777 L454.059 366.777 L437.259 383.577 L428.859 384.977 Z M442.859 363.977 L449.859 370.977 M420.8 366.777 C434.459 365.659 414.47 386.58 426.376 385.348" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Reset Tube': '<g transform="translate(12 12) scale(0.714286) translate(-627.8 -372.8)"><ellipse cx="627.8" cy="363" rx="11.2" ry="4.2" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><path d="M616.6 363 L616.6 382.6 C616.6 388.2 639 388.2 639 382.6 L639 363 M622.2 367.2 L622.2 385.4 M633.4 367.2 L633.4 385.4 M616.6 372.8 C622.2 378.4 633.4 378.4 639 372.8" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Fast Draft': '<g transform="translate(12 12) scale(0.602558) translate(-48.8 -528.476)"><path d="M36.2 524.681 L48.8 517.681 L61.4 524.681 L61.4 541.481 L48.8 545.681 L36.2 541.481 Z M36.2 524.681 L48.8 530.281 L61.4 524.681 M48.8 530.281 L48.8 545.681" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><ellipse cx="49.086" cy="514.567" rx="4.926" ry="1.847" fill="none" stroke="#2f3135" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" /><path d="M44.16 514.567 L44.16 523.188 C44.16 525.651 54.012 525.651 54.012 523.188 L54.012 514.567 M46.623 516.414 L46.623 524.419 M51.549 516.414 L51.549 524.419 M44.16 518.877 C46.623 521.34 51.549 521.34 54.012 518.877" fill="none" stroke="#2f3135" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" /><ellipse cx="49.086" cy="515.078" rx="4.926" ry="1.847" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><path d="M44.16 515.078 L44.16 523.699 C44.16 526.162 54.012 526.162 54.012 523.699 L54.012 515.078 M46.623 516.926 L46.623 524.931 M51.549 516.926 L51.549 524.931 M44.16 519.389 C46.623 521.852 51.549 521.852 54.012 519.389" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Plane Deform': '<g transform="translate(12 12) scale(0.659032) translate(-241.304 -528.828)"><line x1="247.744" y1="519.214" x2="247.744" y2="513.614" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><polyline points="250.544,516.414 247.744,513.614 244.944,516.414" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><path d="M226.4 534.751 L240.039 527.8 L257.479 535.007 L243.7 542.778 Z M231.078 532.598 L247.744 540.169 M236.315 529.989 L252.223 537.054" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><path d="M226.23 534.903 L237.43 519.503 L254.23 526.503 L243.03 543.303 Z M230.108 530.004 L246.267 537.828 M234.417 524.191 L249.817 531.391" fill="none" stroke="#2f3135" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" /><path d="M226.4 534.967 L237.6 519.567 L254.4 526.567 L243.2 543.367 Z M230.277 530.069 L246.437 537.892 M234.587 524.255 L249.987 531.455" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><line x1="234.417" y1="528" x2="247.031" y2="534.311" fill="none" stroke="#2f3135" stroke-width="4" stroke-miterlimit="10" /><line x1="229.659" y1="533.127" x2="243.191" y2="539.737" fill="none" stroke="#2f3135" stroke-width="4" stroke-miterlimit="10" /></g>',
    'Offset': '<g transform="translate(12 12) scale(0.714286) translate(-436.221 -527.481)"><path d="M423.621 514.881 L448.821 514.881 L448.821 540.081 L423.621 540.081 Z M429.221 520.481 L443.221 520.481 L443.221 534.481 L429.221 534.481 Z M423.621 514.881 L429.221 520.481 M448.821 514.881 L443.221 520.481 M423.621 540.081 L429.221 534.481 M448.821 540.081 L443.221 534.481" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Quad Dome': '<g transform="translate(12 12) scale(0.667177) translate(-627.975 -527.929)"><path d="M613.975 530.692 C613.975 520.64 620.243 512.492 627.975 512.492 C635.707 512.492 641.975 520.64 641.975 530.692 M613.975 530.692 C613.975 537.692 641.975 537.692 641.975 530.692 M627.975 512.492 L627.975 534.892 M622.405 513.989 C618.205 520.989 619.021 530.692 620.421 534.892 M633.575 514.056 C637.775 521.056 636.92 530.995 635.52 535.195 M616.775 520.892 C622.375 525.092 633.575 525.092 639.175 520.892" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><line x1="615.825" y1="527.054" x2="615.525" y2="530.563" fill="none" stroke="#2f3135" stroke-linecap="round" stroke-miterlimit="10" /><line x1="616.105" y1="525.702" x2="615.637" y2="529.845" fill="none" stroke="#2f3135" stroke-width="0.75" stroke-linecap="round" stroke-miterlimit="10" /><line x1="640.108" y1="526.961" x2="640.43" y2="530.664" fill="none" stroke="#2f3135" stroke-linecap="round" stroke-miterlimit="10" /><line x1="639.778" y1="525.292" x2="640.325" y2="529.426" fill="none" stroke="#2f3135" stroke-width="0.75" stroke-linecap="round" stroke-miterlimit="10" /><line x1="617.893" y1="525.577" x2="617.893" y2="527.892" fill="none" stroke="#2f3135" stroke-width="0.75" stroke-linecap="round" stroke-miterlimit="10" /><line x1="620.766" y1="525.092" x2="620.74" y2="527.407" fill="none" stroke="#2f3135" stroke-width="0.75" stroke-linecap="round" stroke-miterlimit="10" /><line x1="635.173" y1="525.161" x2="635.235" y2="527.475" fill="none" stroke="#2f3135" stroke-width="0.75" stroke-linecap="round" stroke-miterlimit="10" /><line x1="638.089" y1="525.577" x2="638.082" y2="527.892" fill="none" stroke="#2f3135" stroke-width="0.75" stroke-linecap="round" stroke-miterlimit="10" /><path d="M613.975 530.549 L613.975 538.11 C613.975 545.119 641.972 545.119 641.972 538.11 L641.972 530.549" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Floater': '<g transform="translate(12 12) scale(0.714286) translate(-48.7972 -586.594)"><path d="M36.2 599.4 L36.2 574.2 L61.4 574.2 L61.4 599.4 M44.16 579.8 L53 579.8 L53 599.4 L44.16 599.4 Z M36.2 574.2 L44.434 579.939 M61.4 574.2 L52.543 580.112 M36.2 599.4 L43.914 599.4 M61.4 599.4 L51.941 599.4" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /></g>',
    'Floater Fit': '<g transform="translate(12 12) scale(0.713881) translate(-241.8 -586.17)"><path d="M227.8 598 C234.8 584 248.8 584 255.8 598" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><ellipse cx="241.821" cy="576.684" rx="6.005" ry="2.252" fill="none" stroke="#2f3135" stroke-width="3" /><path d="M235.817 576.684 L234.942 589.022 M234.942 589.022 C234.942 592.024 248.494 592.279 248.494 589.277 L247.826 576.684 M238.819 578.935 L238.437 590.762 M244.824 578.935 L244.999 590.762 M235.817 583.766 C238.819 586.768 244.824 586.887 247.826 583.885" fill="none" stroke="#2f3135" stroke-width="3" /><ellipse cx="241.821" cy="576.684" rx="6.005" ry="2.252" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><path d="M235.817 576.684 L234.942 589.022 M234.942 589.022 C234.942 592.024 248.494 592.279 248.494 589.277 L247.826 576.684 M238.819 578.935 L238.437 590.762 M244.824 578.935 L244.999 590.762 M235.817 583.766 C238.819 586.768 244.824 586.887 247.826 583.885" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" /><line x1="236.963" y1="586.286" x2="236.749" y2="589.231" fill="none" stroke="#2f3135" stroke-miterlimit="10" /><line x1="246.65" y1="586.414" x2="246.778" y2="589.433" fill="none" stroke="#2f3135" stroke-miterlimit="10" /><line x1="239.907" y1="587.758" x2="243.577" y2="587.705" fill="none" stroke="#2f3135" stroke-miterlimit="10" /><line x1="239.843" y1="588.473" x2="243.577" y2="588.473" fill="none" stroke="#2f3135" stroke-miterlimit="10" /></g>',
    'Lattice': '<path d="M4 8c5-3 11-3 16 0M4 13c5-3 11-3 16 0M4 18c5-3 11-3 16 0M4 8v10M9.3 6v10M14.7 6v10M20 8v10"/>',
    'LP Maker': '<path d="M3 17 7 8l6-3 8 5-2 9-9 2z"/><path d="m7 8 7 4 7-2m-7 4 1 7" opacity=".65"/>',
}
SELECTION_ICON_COLORS = {
    'Region': ('#f3bc6d', '#35564b'),
    'Path': ('#76d7ea', '#35564b'),
    'Grow': ('#84dea6', '#35564b'),
    'Shrink': ('#ff9d86', '#35564b'),
    'Retop Отверстия': ('#ff6262', '#9b4136'),
    'Along Loop': ('#ffa657', '#35564b'),
    'Across Ring': ('#ffa657', '#35564b'),
    'By Angle': ('#e0eb9c', '#35564b'),
}

_CACHE={}
def icon(name):
 if name in _CACHE:return _CACHE[name]
 result=QtGui.QIcon()
 if name not in PATHS:return result
 colors = ('#62c886', '#83dfa2') if name == '_update' else ('#d7a47c', '#e3b38c')
 colors = {
  '_grid_view': ('#a7abb0', '#80bea0'),
  'Retop Полигоны': ('#00a8ed', '#63d4ff'),
  'Retop Select Vertices': ('#d7a47c', '#314c47'),
  'Retop Select Faces': ('#d7a47c', '#314c47'),
  'Retop Select Edges': ('#d7a47c', '#314c47'),
  'Retop Triangle': ('#f0a456', '#ffd095'),
  'Retop N-gon': ('#b68af1', '#d5b8ff'),
 }.get(name, SELECTION_ICON_COLORS.get(name, colors))
 for state,color in zip((QtGui.QIcon.Off, QtGui.QIcon.On), colors):
  body=PATHS[name].replace('currentColor',color)
  svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><g id="glyph" fill="none" stroke="{color}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">{body}</g></svg>'
  pix=QtGui.QPixmap(64,64);pix.fill(QtCore.Qt.transparent);p=QtGui.QPainter(pix)
  renderer = QtSvg.QSvgRenderer(QtCore.QByteArray(svg.encode()))
  if name.startswith("Retop ") and name not in SELECTION_ICON_COLORS:
   # VectorCraft edits can extend past the original 24-unit icon canvas.
   bounds = renderer.boundsOnElement("glyph").adjusted(-1, -1, 1, 1)
   bounds = bounds.united(QtCore.QRectF(0, 0, 24, 24))
   side = max(bounds.width(), bounds.height())
   view_box = QtCore.QRectF(0, 0, side, side)
   view_box.moveCenter(bounds.center())
   renderer.setViewBox(view_box)
   renderer.render(p, QtCore.QRectF(4, 4, 56, 56))
  else:
   renderer.render(p)
  p.end()
  result.addPixmap(pix,QtGui.QIcon.Normal,state)
 _CACHE[name]=result;return result

def mix(base,color,amount):
 base,color=QtGui.QColor(base),QtGui.QColor(color)
 return QtGui.QColor.fromRgbF(*(a+(b-a)*amount for a,b in zip(base.getRgbF()[:3],color.getRgbF()[:3])))

_TOOL_CACHE={}
def tool_pixmap(name,color,size,ratio=1.0,progress=None,ghost=False):
 """Toolbox pictogram in one colour; progress traces its strokes, ghost draws a dashed cage."""
 step=None if progress is None else round(max(0.0,min(1.0,progress))*30)
 key=(name,color,size.width(),size.height(),ratio,step,ghost)
 if key in _TOOL_CACHE:return _TOOL_CACHE[key]
 stroke=f'stroke="{color}" stroke-width="1.5"'
 if ghost:stroke=f'stroke="{color}" stroke-width="1.1" stroke-dasharray="1.6 1.6" opacity=".75"'
 elif step is not None:
  # QtSvg restarts the dash on every subpath, so all strokes trace together.
  stroke+=f' stroke-dasharray="100 100" stroke-dashoffset="{100-step*100/30:.2f}"'
 svg=(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><g fill="none" {stroke} stroke-linecap="round" '
      f'stroke-linejoin="round">{PATHS.get(name,"").replace("currentColor",color)}</g></svg>')
 pix=QtGui.QPixmap(round(size.width()*ratio),round(size.height()*ratio));pix.fill(QtCore.Qt.transparent)
 painter=QtGui.QPainter(pix);QtSvg.QSvgRenderer(QtCore.QByteArray(svg.encode())).render(painter);painter.end()
 pix.setDevicePixelRatio(ratio)
 if len(_TOOL_CACHE)>4000:_TOOL_CACHE.clear()
 _TOOL_CACHE[key]=pix;return pix

class NeonTube(QtWidgets.QWidget):
 """Section rule that lights outward from the title."""
 def __init__(self,color,index,parent,*,reverse=False):
  super().__init__(parent);self.color=QtGui.QColor(color);self.index=index
  self.reverse=reverse
  self.setFixedHeight(18);self.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents)
  self.lit=1.0;self.reveal=1.0;self.level=self._target=1.0;self._motions={}
 def _tween(self,attr,end,duration):
  old=self._motions.pop(attr,None)
  if old is not None:old.stop()
  motion=QtCore.QVariantAnimation(self);motion.setStartValue(float(getattr(self,attr)));motion.setEndValue(float(end))
  motion.setDuration(duration);motion.setEasingCurve(QtCore.QEasingCurve.OutCubic)
  steps=max(4,round(duration/42))  # about 24 frames a second
  motion.valueChanged.connect(lambda value,a=attr:self._frame(a,value,steps))
  self._motions[attr]=motion;motion.start()
 def _frame(self,attr,value,steps):
  value=round(value*steps)/steps
  if getattr(self,attr)!=value:setattr(self,attr,value);self.update()
 def ignite(self,delay=0):
  for attr in ('lit','reveal'):
   old=self._motions.pop(attr,None)
   if old is not None:old.stop()
  self.lit=1.0;self.reveal=0.0;self.update()
  # A child timer: Maya 2025's PySide6 lacks singleShot(msec, context, callable).
  if not hasattr(self,'_delay'):
   self._delay=QtCore.QTimer(self);self._delay.setSingleShot(True)
   self._delay.timeout.connect(lambda:self._tween('reveal',1.0,600))
  self._delay.start(delay)
 def extinguish(self):self._tween('lit',0.0,150)
 def set_level(self,level,animate=True):
  if abs(level-self._target)<=1e-3:return
  self._target=level
  if animate:self._tween('level',level,400);return
  # Selection-mode switches: one repaint instead of a 0.4 s fade over the translucent window.
  old=self._motions.pop('level',None)
  if old is not None:old.stop()
  self.level=level;self.update()
 def showEvent(self,event):
  super().showEvent(event)
  if self.lit>.5:self.ignite(150+self.index*120)
 def paintEvent(self,event):
  p=QtGui.QPainter(self);p.setRenderHint(QtGui.QPainter.Antialiasing)
  cy,x0,x1=self.height()/2,4.0,self.width()-4.0
  p.setPen(QtGui.QPen(QtGui.QColor('#404349'),1));p.setBrush(QtGui.QColor('#36383d'))
  p.drawRoundedRect(QtCore.QRectF(x0,cy-2,x1-x0,4),2,2)
  p.setPen(QtCore.Qt.NoPen);p.setBrush(QtGui.QColor('#55585e'))
  for x in (x0,x1):p.drawRoundedRect(QtCore.QRectF(x-2,cy-3,4,6),1,1)
  strength=self.lit*(.45+.55*self.reveal)
  if strength<.01:return
  # level: 0 another section works, 1 normal, 2 this section works.
  level=self.level;core=.55+.45*min(level,1);glow=.3+.7*min(level,1)+.8*max(level-1,0)
  extent = x0 + (x1 - x0) * self.reveal + 2
  start = self.width() - extent if self.reverse else 0
  p.setClipRect(QtCore.QRectF(start, 0, extent, self.height()))
  def line(width,color,alpha):
   c=QtGui.QColor(color);c.setAlphaF(max(0.0,min(1.0,alpha)))
   p.setPen(QtGui.QPen(c,width,QtCore.Qt.SolidLine,QtCore.Qt.RoundCap));p.drawLine(QtCore.QPointF(x0,cy),QtCore.QPointF(x1,cy))
  for spread,alpha in ((3.5,.10),(2,.22),(1,.40)):line(4+2*spread*min(glow,1.6),self.color,alpha*glow*strength)
  line(4,self.color,core*strength)
  line(1+max(level-1,0),'#ffffff',(.53+.33*max(level-1,0))*core*strength)
  p.end()

class SectionHead(QtWidgets.QToolButton):
 """Section title that paints its own colour: a colour change is one repaint, not a restyle."""
 _model_pack_color='#6f737a'
 def set_color(self,color):
  if color!=self._model_pack_color:self._model_pack_color=color;self.update()
 def paintEvent(self,event):
  p=QtGui.QPainter(self);p.setRenderHint(QtGui.QPainter.Antialiasing)
  color=QtGui.QColor(self._model_pack_color)
  if not self.isChecked():
   p.setFont(self.font());p.setPen(color)
   label=self.fontMetrics().elidedText(self.text(),QtCore.Qt.ElideRight,max(0,self.width()-50))
   width=self.fontMetrics().horizontalAdvance(label)
   center=self.width()/2;cy=self.height()/2
   p.drawText(self.rect(),QtCore.Qt.AlignCenter,label)
   p.setPen(QtGui.QPen(color,3,QtCore.Qt.SolidLine,QtCore.Qt.RoundCap))
   left=center-width/2-12;right=center+width/2+12
   if left>8:p.drawLine(QtCore.QPointF(8,cy),QtCore.QPointF(left,cy))
   if right<self.width()-8:p.drawLine(QtCore.QPointF(right,cy),QtCore.QPointF(self.width()-8,cy))
   p.end();return
  label=self.text().split('   · ')[0]
  length=self.fontMetrics().horizontalAdvance(label)
  center=self.height()/2;cx=self.width()/2
  top=center-length/2-12;bottom=center+length/2+12
  # Both segments need room; compact sections show the centered label alone.
  if top-5>=16 and self.height()-5-bottom>=16:
   p.setPen(QtGui.QPen(color,3,QtCore.Qt.SolidLine,QtCore.Qt.RoundCap))
   p.drawLine(QtCore.QPointF(cx,5),QtCore.QPointF(cx,top))
   p.drawLine(QtCore.QPointF(cx,bottom),QtCore.QPointF(cx,self.height()-5))
  p.translate(0,self.height());p.rotate(-90)
  p.setFont(self.font());p.setPen(color)
  p.drawText(QtCore.QRectF(0,0,self.height(),self.width()),QtCore.Qt.AlignCenter,label);p.end()

_COMPONENT_SECTIONS=(('polymeshEdge','Edges'),('polymeshFace','Surface'),('polymeshVertex',None),
                     ('controlVertex','Curves'),('editPoint','Curves'))
def selection_context(cmds):
 """Toolbox section that fits Maya's selection mode, or None when no single section fits."""
 # Object-component mode (marking menu, F9-F11) keeps the object hilited and uses the -ocm mask.
 if cmds.ls(hilite=True,head=1):scope={'ocm':True}
 elif cmds.selectMode(q=True,component=True):scope={}
 elif cmds.selectMode(q=True,object=True):
  shapes=cmds.listRelatives(cmds.ls(sl=True,objectsOnly=True,head=50) or [],shapes=True,noIntermediate=True,fullPath=True) or []
  types={cmds.nodeType(shape) for shape in shapes}
  return 'Curves' if types=={'nurbsCurve'} else 'Mesh'
 else:return None
 hits={section for flag,section in _COMPONENT_SECTIONS if cmds.selectType(q=True,**scope,**{flag:True})}
 return next(iter(hits)) if len(hits)==1 else None

def group_tools(window,data):
 layout=window.layout();buttons={w.text():w for w in window.findChildren(QtWidgets.QPushButton) if w.text() in PATHS}
 assert set(buttons)=={x[0] for x in data},'A toolbox button is missing'
 from model_pack_compact_tools import compact
 buttons,groups=compact(window,buttons,GROUPS)
 container=QtWidgets.QWidget(window);outer=QtWidgets.QVBoxLayout(container)
 outer.setContentsMargins(0,0,0,0);outer.setSpacing(10);outer.setAlignment(QtCore.Qt.AlignTop)
 window.tool_groups={};window.tool_tubes={}
 for index,(name,labels) in enumerate(groups.items()):
  hue=SECTION_COLORS[name][0]
  row=QtWidgets.QWidget(container);row_layout=QtWidgets.QHBoxLayout(row);row_layout.setContentsMargins(0,0,0,0);row_layout.setSpacing(10)
  row.setSizePolicy(QtWidgets.QSizePolicy.Preferred,QtWidgets.QSizePolicy.Maximum)
  head=SectionHead(row);head.setText({'Curves':'Curve','Edges':'Edge'}.get(name,name));head.setCheckable(True);head.setChecked(True)
  head.setToolButtonStyle(QtCore.Qt.ToolButtonTextOnly);head.setCursor(QtCore.Qt.PointingHandCursor)
  head.setStyleSheet('QToolButton{background:transparent;border:0;padding:0;min-height:25px;font-size:17px;}')
  font = QtGui.QFont()
  font.setFamilies(['Bahnschrift', 'Segoe UI'])
  font.setPixelSize(17)
  font.setWeight(QtGui.QFont.DemiBold)
  font.setLetterSpacing(QtGui.QFont.AbsoluteSpacing, 1.25)
  head.setFont(font)
  tubes = (NeonTube(hue, index, row, reverse=True), NeonTube(hue, index, row))
  head.setFixedWidth(26)
  head.setMinimumHeight(max(90,head.fontMetrics().horizontalAdvance(name)+20))
  head.setSizePolicy(QtWidgets.QSizePolicy.Fixed,QtWidgets.QSizePolicy.Expanding)
  row_layout.setSpacing(5)
  row_layout.addWidget(head)
  for tube in tubes:tube.hide()
  outer.addWidget(row)
  body=QtWidgets.QWidget(container);grid=QtWidgets.QGridLayout(body);grid.setContentsMargins(0,0,0,0);grid.setSpacing(5)
  # On the body, not the buttons: a button dragged to another section takes that section's colour.
  body.setProperty('sectionColor',hue)
  for i,label in enumerate(labels):
   btn=buttons[label];layout.removeWidget(btn);grid.addWidget(btn,i//2,i%2)
  grid.setColumnStretch(0,1);grid.setColumnStretch(1,1);row_layout.addWidget(body,1)
  def toggle(checked, body=body, tubes=tubes, head=head):
   if checked:
    head.setMinimumSize(26,max(90,head.fontMetrics().horizontalAdvance(head.text().split('   · ')[0])+20));head.setMaximumSize(26,16777215)
    head.setSizePolicy(QtWidgets.QSizePolicy.Fixed,QtWidgets.QSizePolicy.Expanding)
   else:
    head.setMinimumSize(0,30);head.setMaximumSize(16777215,30)
    head.setSizePolicy(QtWidgets.QSizePolicy.Expanding,QtWidgets.QSizePolicy.Fixed)
   body.setVisible(checked)
   head.updateGeometry();head.update()
   for tube in tubes:
    if checked:tube.ignite()
    else:tube.extinguish()
  head.toggled.connect(toggle);window.tool_groups[name]=(head,body);window.tool_tubes[name]=tubes
 def refresh_sections(*_,animate=True):
  live={name:next((b.text() for b in body.findChildren(QtWidgets.QPushButton) if b.isChecked()),None)
        for name,(head,body) in window.tool_groups.items()}
  # Every section in use lights up: the running tool's and the one that fits the selection mode.
  busy={name for name,label in live.items() if label}|({window.selection_section}-{None})
  for name,(head,body) in window.tool_groups.items():
   hue=SECTION_COLORS[name][0];level=1 if not busy else 2 if name in busy else 0
   for tube in window.tool_tubes[name]:
    tube.set_level(level, animate)
   color='#6f737a' if not head.isChecked() else hue if level else mix('#6f737a',hue,.65).name()
   text={'Curves':'Curve','Edges':'Edge'}.get(name,name)+(f'   · {live[name]}' if live[name] and not head.isChecked() else '')
   if head.text()!=text:head.setText(text)
   head.set_color(color)
 for head,_ in window.tool_groups.values():head.toggled.connect(refresh_sections)
 for btn in buttons.values():btn.toggled.connect(refresh_sections)
 window.selection_section=None;window.refresh_sections=refresh_sections
 def follow_selection_mode():
  if not container.isVisible():return
  try:
   from maya import cmds
   section=selection_context(cmds)
  except Exception:
   section=None  # a scene being opened or closed can refuse queries for a moment
  if section!=window.selection_section:window.selection_section=section;refresh_sections(animate=False)
 # shortcut: polls a few cheap queries every 250 ms; switch to scriptJobs if it ever shows in profiles.
 window.selection_timer=QtCore.QTimer(container);window.selection_timer.setInterval(250)
 window.selection_timer.timeout.connect(follow_selection_mode);window.selection_timer.start()
 refresh_sections()
 layout.addWidget(container,1,0,(len(data)+1)//2,2);window.tool_container=container

 from model_pack_customize import Customization
 window._customize = Customization(window, buttons, groups)
 from model_pack_icon_view import IconView
 window._icon_view = IconView(window)

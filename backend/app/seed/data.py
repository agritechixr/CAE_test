"""Starting catalogue: examinations, marking schemes, patterns and syllabus.

Every pattern is seeded with is_verified=False. An admin must compare it with
the latest official notification and correct it before tests go on sale.
Edit this data (or later, the admin dashboard): no code changes are needed.
"""

MARKING_SCHEMES = [
    {
        "code": "GATE",
        "name": "GATE (1/3 negative for MCQ; none for MSQ/NAT)",
        "rules": {
            "MCQ": {"negative_fraction": "1/3"},
            "MSQ": {"negative_fraction": "0", "partial": "none"},
            "NAT": {"negative_fraction": "0"},
        },
    },
    {
        "code": "PLUS4_MINUS1",
        "name": "+4 / -1 per MCQ",
        "rules": {"MCQ": {"negative_marks": "1"}},
    },
    {
        "code": "QUARTER_NEGATIVE",
        "name": "1/4 negative for MCQ",
        "rules": {"MCQ": {"negative_fraction": "1/4"}},
    },
    {
        "code": "NO_NEGATIVE",
        "name": "No negative marking",
        "rules": {"MCQ": {}, "MSQ": {"partial": "none"}, "NAT": {}},
    },
]

# Subjects are shared across examinations. Each topic is (name, [subtopics]).
SUBJECTS = [
    ("GA", "General Aptitude", [
        ("Verbal Aptitude", []),
        ("Quantitative Aptitude", []),
        ("Analytical Aptitude", []),
        ("Spatial Aptitude", []),
    ]),
    ("ENGG_MATH", "Engineering Mathematics", [
        ("Linear Algebra", ["Matrices and determinants", "Systems of linear equations", "Eigenvalues and eigenvectors"]),
        ("Calculus", ["Limits, continuity and differentiability", "Mean value theorems", "Maxima and minima",
                      "Definite and improper integrals", "Partial derivatives"]),
        ("Vector Calculus", ["Gradient, divergence and curl", "Line, surface and volume integrals"]),
        ("Differential Equations", ["First order equations", "Higher order linear equations",
                                    "Partial differential equations"]),
        ("Probability and Statistics", ["Probability and distributions", "Mean, median, mode and standard deviation",
                                        "Correlation and regression"]),
        ("Numerical Methods", ["Solution of non-linear equations", "Numerical integration",
                               "Numerical solution of ODEs"]),
    ]),
    ("FARM_MACHINERY", "Farm Machinery", [
        ("Machine Design", ["Design of shafts, keys and couplings", "Gears and bearings", "Belt and chain drives",
                            "Springs and clutches"]),
        ("Farm Machinery", ["Tillage implements", "Sowing and planting machinery", "Fertiliser application",
                            "Plant protection equipment", "Harvesting and threshing machinery",
                            "Testing and performance of farm machinery", "Cost of operation"]),
    ]),
    ("FARM_POWER", "Farm Power", [
        ("Sources of Power", ["Human and animal power", "Renewable sources of farm power"]),
        ("IC Engines", ["Thermodynamic cycles", "Engine components and systems", "Engine performance"]),
        ("Tractors and Power Tillers", ["Transmission systems", "Traction and stability", "Hydraulics and hitching",
                                        "Tractor testing"]),
    ]),
    ("SWCE", "Soil and Water Conservation Engineering", [
        ("Fluid Mechanics", ["Fluid statics", "Fluid kinematics and dynamics", "Flow through pipes",
                             "Open channel flow", "Dimensional analysis"]),
        ("Soil Mechanics", ["Index properties and classification", "Permeability and seepage",
                            "Compaction and consolidation", "Shear strength", "Slope stability"]),
        ("Hydrology", ["Precipitation and its measurement", "Infiltration and evaporation", "Runoff estimation",
                       "Hydrographs", "Flood routing"]),
        ("Surveying and Levelling", ["Chain and compass surveying", "Levelling", "Contouring",
                                     "Area and volume computation"]),
        ("Soil and Water Erosion", ["Water erosion and its estimation", "Wind erosion",
                                    "Erosion control measures", "Terraces and bunds"]),
        ("Watershed Management", ["Watershed characteristics", "Water harvesting structures",
                                  "Gully control structures"]),
    ]),
    ("IDE", "Irrigation and Drainage Engineering", [
        ("Soil-Water-Plant Relationship", ["Soil moisture constants", "Evapotranspiration", "Irrigation scheduling"]),
        ("Irrigation Water Conveyance and Application Methods", ["Canals and lining", "Surface irrigation",
                                                                 "Sprinkler irrigation", "Drip irrigation",
                                                                 "Irrigation efficiencies"]),
        ("Agricultural Drainage", ["Surface drainage", "Subsurface drainage design", "Salinity and alkalinity"]),
        ("Groundwater Hydrology", ["Aquifer properties", "Well hydraulics"]),
        ("Wells and Pumps", ["Well construction", "Centrifugal and other pumps", "Pump selection and performance"]),
    ]),
    ("APE", "Agricultural Processing Engineering", [
        ("Engineering Properties of Agricultural Produce", []),
        ("Size Reduction", []),
        ("Mixing", []),
        ("Mechanical Separation", ["Cleaning and grading", "Sieving", "Centrifugation and filtration"]),
        ("Drying", ["Psychrometry", "Drying theory and rate", "Grain dryers"]),
        ("Storage", ["Storage structures", "Controlled atmosphere storage"]),
        ("Processing of Cereals, Pulses and Oilseeds", ["Parboiling and milling", "Pulse milling",
                                                        "Oil expression and extraction"]),
        ("Material Handling", ["Conveyors and elevators"]),
    ]),
    ("DFE", "Dairy and Food Engineering", [
        ("Heat and Mass Transfer", ["Conduction, convection and radiation", "Heat exchangers", "Mass transfer"]),
        ("Thermal Processing", ["Pasteurisation and sterilisation", "Thermal death kinetics"]),
        ("Evaporation", []),
        ("Refrigeration and Freezing", []),
        ("Dairy Processing", ["Homogenisation", "Butter, cheese and milk powder"]),
        ("Food Preservation", []),
    ]),
    ("RE", "Renewable Energy and Rural Electrification", [
        ("Solar Energy", []),
        ("Biomass and Biogas", []),
        ("Wind Energy", []),
        ("Electrical Machines and Rural Electrification", []),
    ]),
    ("SOM", "Engineering Mechanics and Strength of Materials", [
        ("Engineering Mechanics", []),
        ("Strength of Materials", ["Stress and strain", "Shear force and bending moment", "Torsion",
                                   "Deflection of beams", "Columns"]),
    ]),
    ("GS", "General Studies", [
        ("Current Affairs", []),
        ("Indian Polity and Economy", []),
        ("History and Geography", []),
        ("General Science", []),
    ]),
]

GATE_CORE = ["GA", "ENGG_MATH", "FARM_MACHINERY", "FARM_POWER", "SWCE", "IDE", "APE", "DFE"]
TECHNICAL = ["ENGG_MATH", "FARM_MACHINERY", "FARM_POWER", "SWCE", "IDE", "APE", "DFE", "RE", "SOM"]

EXAMINATIONS = [
    {
        "code": "GATE_AG",
        "name": "GATE Agricultural Engineering",
        "short_name": "GATE AG",
        "conducting_body": "IISc / IITs (on rotation)",
        "description": "Graduate Aptitude Test in Engineering, Agricultural Engineering paper (AG).",
        "subjects": GATE_CORE,
        "weightage": {"GA": 15, "ENGG_MATH": 13},
        "patterns": [{
            "name": "GATE AG computer-based test",
            "effective_from_year": 2024,
            "duration_minutes": 180,
            "total_questions": 65,
            "total_marks": 100,
            "marking_scheme": "GATE",
            "blueprint": {"sections": [
                {"name": "General Aptitude", "questions": 10, "marks": 15, "subject_codes": ["GA"]},
                {"name": "Agricultural Engineering", "questions": 55, "marks": 85,
                 "subject_codes": [c for c in GATE_CORE if c != "GA"]},
            ], "question_types": ["MCQ", "MSQ", "NAT"], "mark_values": [1, 2]},
            "source_note": "Check against the current GATE information brochure and AG syllabus.",
        }],
    },
    {
        "code": "ICAR_PG",
        "name": "ICAR AIEEA PG - Agricultural Engineering",
        "short_name": "ICAR PG",
        "conducting_body": "NTA for ICAR",
        "description": "All India Entrance Examination for Admission to PG programmes, Agricultural Engineering subject group.",
        "subjects": TECHNICAL,
        "weightage": {},
        "patterns": [{
            "name": "ICAR AIEEA PG computer-based test",
            "effective_from_year": 2024,
            "duration_minutes": 120,
            "total_questions": 120,
            "total_marks": 480,
            "marking_scheme": "PLUS4_MINUS1",
            "blueprint": {"sections": [
                {"name": "Agricultural Engineering", "questions": 120, "marks": 480, "subject_codes": TECHNICAL},
            ], "question_types": ["MCQ"], "mark_values": [4]},
            "source_note": "Check the current ICAR/NTA information bulletin: admission routes have changed in recent years.",
        }],
    },
    {
        "code": "BPSC_AE",
        "name": "BPSC Agricultural Engineering",
        "short_name": "BPSC",
        "conducting_body": "Bihar Public Service Commission",
        "description": "Agricultural Engineering posts recruited by BPSC. Add the pattern from the current advertisement.",
        "subjects": TECHNICAL + ["GS"],
        "weightage": {},
        "patterns": [],
    },
    {
        "code": "STATE_AE",
        "name": "State Agricultural Engineering Examinations",
        "short_name": "State AE",
        "conducting_body": "State PSCs / Agriculture departments",
        "description": "Agricultural Engineer / Assistant Agricultural Engineer recruitment by state bodies.",
        "subjects": TECHNICAL + ["GS"],
        "weightage": {},
        "patterns": [],
    },
    {
        "code": "UPSC_IES",
        "name": "UPSC (Agricultural Engineering)",
        "short_name": "UPSC",
        "conducting_body": "Union Public Service Commission",
        "description": "Inactive until the exact UPSC examination is confirmed: Engineering Services (ESE) has no "
                       "Agricultural Engineering stream.",
        "is_active": False,
        "subjects": TECHNICAL,
        "weightage": {},
        "patterns": [],
    },
]

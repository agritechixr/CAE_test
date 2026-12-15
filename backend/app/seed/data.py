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
        "code": "THIRD_NEGATIVE",
        "name": "1/3 negative for MCQ",
        "rules": {"MCQ": {"negative_fraction": "1/3"}},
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
    # ---- Sections 1-7: official GATE 2026 AG syllabus (syllabus/AG_2026_Syllabus.pdf) ----
    ("ENGG_MATH", "Engineering Mathematics", [
        ("Linear Algebra", [
            "Matrices and determinants", "Linear and orthogonal transformations", "Cayley-Hamilton theorem",
            "Eigenvalues and eigenvectors", "Solutions of linear equations"]),
        ("Calculus", [
            "Limit, continuity and differentiability", "Partial derivatives",
            "Homogeneous functions and Euler's theorem", "Total differentiation",
            "Maxima and minima of functions of several independent variables",
            "Sequences and series - infinite series and tests for convergence",
            "Fourier, Taylor and Maclaurin series"]),
        ("Vector Calculus", [
            "Vector differentiation", "Scalar and vector point functions",
            "Vector differential operators - del, gradient, divergence and curl",
            "Physical interpretations - line, surface and volume integrals", "Stokes, Gauss and Green's theorems"]),
        ("Differential Equations", [
            "Linear and non-linear first order ODEs", "Homogeneous differential equations",
            "Higher order linear ODEs with constant coefficients", "Laplace transforms and their inverse",
            "Partial differential equations - Laplace, heat and wave equations"]),
        ("Probability and Statistics", [
            "Mean, median, mode and standard deviation", "Random variables",
            "Poisson, normal and binomial distributions", "Correlation and regression analysis"]),
        ("Numerical Methods", [
            "Solutions of linear and non-linear algebraic equations",
            "Numerical integration - trapezoidal and Simpson's rule", "Numerical solutions of ODEs"]),
    ]),
    ("FARM_MACHINERY", "Farm Machinery", [
        ("Machine Design", [
            "Design and selection of machine elements - gears, pulleys, chains and sprockets, belts",
            "Overload safety devices used in farm machinery",
            "Measurement of force, stress, torque, speed, displacement and acceleration",
            "Shafts, couplings, keys, bearings and knuckle joints"]),
        ("Farm Machinery", [
            "Soil tillage", "Forces acting on a tillage tool", "Hitch systems and hitching of tillage implements",
            "Manual, animal and power operated tillage equipment",
            "Sowing, planting and fertilizer application equipment", "Inter-cultivation and spraying equipment",
            "Mowing and chaff cutting equipment", "Harvesting and threshing equipment",
            "Performance parameters - field capacity, efficiency, application rate and losses",
            "Cost analysis of implements and tractors"]),
    ]),
    ("FARM_POWER", "Farm Power", [
        ("Sources of Power", [
            "Human and animal power", "Mechanical and electrical power", "Wind, solar and biomass", "Bio-fuels"]),
        ("Farm Power", [
            "Thermodynamic principles of I.C. engines", "I.C. engine cycles", "Engine components",
            "Fuels and combustion", "Lubricants and their properties",
            "I.C. engine systems - fuel, cooling, lubrication, ignition, electrical, intake and exhaust",
            "Selection, operation, maintenance and repair of I.C. engines", "Power efficiencies and measurement",
            "Calculation of power, torque, fuel consumption, heat load and power losses",
            "Performance index and cost analysis"]),
        ("Tractors and Power Tillers", [
            "Types, selection, maintenance and repair of tractors and power tillers", "Tractor clutches and brakes",
            "Power transmission - gear trains, differential, final drives and power take-off",
            "Mechanics of tractor chassis", "Traction theory",
            "Three point hitches - free link and restrained link operations",
            "Steering and hydraulic control systems", "Tractor tests and performance",
            "Human engineering and safety in design of tractors and implements"]),
    ]),
    ("SWCE", "Soil and Water Conservation Engineering", [
        ("Fluid Mechanics", [
            "Ideal and real fluids, properties of fluids", "Hydrostatic pressure and its measurement",
            "Continuity equation, kinematics and dynamics of flow", "Bernoulli's theorem",
            "Laminar and turbulent flow in pipes - Darcy-Weisbach, Hazen-Williams, Moody's diagram",
            "Flow through orifices, weirs and notches", "Flow in open channels",
            "Dimensional analysis and dimensionless numbers"]),
        ("Soil Mechanics", [
            "Engineering properties of soils", "Fundamental definitions and relationships",
            "Index properties of soils", "Permeability and seepage analysis", "Shear strength and Mohr's circle of stress",
            "Active and passive earth pressures", "Stability of slopes",
            "Terzaghi's one dimensional consolidation theory"]),
        ("Hydrology", [
            "Hydrological cycle and measurement of its components",
            "Meteorological parameters and their measurement", "Analysis of precipitation data", "Runoff estimation",
            "Hydrograph analysis and unit hydrograph theory", "Stream flow measurement",
            "Flood routing - reservoir and channel routing", "Infiltration - indices and equations",
            "Drought and its classification"]),
        ("Surveying and Leveling", [
            "Measurement of distance and area", "Instruments for surveying and levelling",
            "Chain surveying and methods of traversing", "Measurement of angles and bearings", "Plane table surveying",
            "Types of levelling", "Theodolite traversing", "Contouring", "Total station and introduction to GPS survey",
            "Computation of areas and volumes"]),
        ("Soil and Water Erosion", [
            "Mechanics of wind and water erosion", "Soil erosion types and factors affecting erosion",
            "Soil loss estimation", "Biological and engineering measures to control erosion", "Terraces and bunds",
            "Vegetative waterways", "Gully control structures - drop, drop inlet and chute spillways", "Earthen dams"]),
        ("Watershed Management", [
            "Watershed characterization", "Land use capability classification", "Water budgeting in watershed",
            "Rainwater harvesting", "Check dams and farm ponds"]),
    ]),
    ("IDE", "Irrigation and Drainage Engineering", [
        ("Soil-Water-Plant Relationship", [
            "Water requirement of crops", "Consumptive use and evapotranspiration",
            "Measurement of infiltration and soil moisture", "Irrigation water infiltration"]),
        ("Irrigation Water Conveyance and Application Methods", [
            "Design of irrigation channels and underground pipelines", "Irrigation scheduling",
            "Surface irrigation methods", "Sprinkler irrigation", "Micro irrigation",
            "Design and evaluation of irrigation methods", "Irrigation efficiencies"]),
        ("Agricultural Drainage", [
            "Drainage coefficient", "Planning, design and layout of surface drainage systems",
            "Planning, design and layout of subsurface drainage systems", "Leaching requirement and salinity control",
            "Irrigation and drainage water quality and reuse", "Non-conventional drainage systems"]),
        ("Groundwater Hydrology", [
            "Groundwater occurrence", "Darcy's law",
            "Steady and unsteady flow in confined and unconfined aquifers", "Groundwater exploration techniques",
            "Groundwater recharge estimation and artificial recharge techniques"]),
        ("Wells and Pumps", [
            "Types of wells", "Steady flow through wells", "Design and construction of water wells",
            "Classification of pumps", "Pump characteristics", "Pump selection and installation"]),
    ]),
    ("APE", "Agricultural Process Engineering", [
        ("Engineering Properties of Agricultural Produce", [
            "Physical properties", "Thermal properties", "Frictional properties", "Rheological properties",
            "Electrical properties"]),
        ("Evaporation and Drying", [
            "Concentration and drying of liquid foods", "Evaporators", "Tray, drum and spray dryers",
            "Hydrothermal treatments", "Drying and milling of cereals, pulses and oilseeds", "Drying kinetics",
            "Psychrometry - properties of air-water vapour mixture"]),
        ("Size Reduction and Material Handling", [
            "Mechanics and energy requirement in size reduction", "Particle size analysis for comminuted solids",
            "Size separation by screening", "Fluidization of granular solids",
            "Pneumatic, bucket, screw and belt conveying", "Cleaning and grading", "Effectiveness of separation",
            "Centrifugal separation of solids, liquids and gases", "Homogenization",
            "Filtration and membrane separation"]),
        ("Processing of Agricultural Produce", [
            "Processing of seeds and spices", "Processing of fruits and vegetables",
            "Value addition of agricultural produce"]),
        ("Storage Systems", [
            "Controlled and modified atmosphere storage", "Perishable food storage", "Godowns, bins and grain silos",
            "Packaging materials and machines"]),
    ]),
    ("DFE", "Dairy and Food Engineering", [
        ("Heat and Mass Transfer", [
            "Steady state heat transfer in conduction, convection and radiation",
            "Transient heat transfer in simple geometry", "Working principles of heat exchangers",
            "Diffusive and convective mass transfer",
            "Simultaneous heat and mass transfer in agricultural processing operations",
            "Material and energy balances in food processing systems",
            "Water activity, sorption and desorption isotherms"]),
        ("Preservation of Food", [
            "Kinetics of microbial death", "Pasteurization and sterilization of milk and other liquid foods",
            "Preservation of food by cooling and freezing", "Refrigeration and cold storage basics and applications"]),
    ]),
    # ---- CWC Management Trainee (Technical): advertisement CWC/1-Manpower/DR/Rectt/2024/01, page 12 ----
    ("BASIC_AGRI", "Basic Agriculture", [
        ("Principles of Crop Production", []), ("Crop Protection", []), ("Post-harvest Care", []),
        ("Grain Protection", []), ("Agriculture Extension", []), ("Horticulture", []), ("Animal Husbandry", []),
        ("Distribution and Economic Scenario", []),
    ]),
    ("BIOTECH", "Biotechnology", [
        ("Microbes: Beneficial and Harmful", []), ("Genetic Engineering", []), ("Biotechnological Principles", []),
        ("Economic Biotechnology", []), ("Pathogens and Control", []), ("Recent Trends", []),
    ]),
    ("ENTOMOLOGY", "Entomology", [
        ("Basic Entomology", []), ("Economic Entomology", []), ("Beneficial and Harmful Insects", []),
        ("Integrated Pest Management (IPM)", []), ("Storage Entomology", []), ("Vertebrate Pests", []),
        ("Taxonomy", []), ("Insect Pest Management", []),
    ]),
    ("CHEMISTRY", "Chemistry", [
        ("Physical Chemistry", []), ("Inorganic Chemistry", []), ("Organic Chemistry", []),
    ]),
    # Aptitude tests of the CWC paper: the advertisement gives no topic list for these.
    ("GEN_AWARENESS", "General Awareness", []),
    ("ENGLISH", "English Language", []),
    ("REASONING_COMPUTER", "Reasoning and Computer Aptitude", []),
    ("DATA_QUANT", "Data Analysis & Interpretation and Quantitative Aptitude", []),
    # ---- Additional subjects for ICAR / BPSC / state exams (not in the GATE AG syllabus) ----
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
    # ---- UPPSC AE (advertisement A-9/E-1/2024): papers common to all engineering branches ----
    ("UP_GK", "General Knowledge", [
        ("Current Affairs", []), ("Indian History", []), ("Indian Geography", []), ("Indian Polity", []),
        ("General Science / Science in Everyday Life", []), ("Important Events", []),
    ]),
    ("GEN_HINDI", "General Hindi (सामान्य हिंदी)", [
        ("हिंदी भाषा का मूलभूत ज्ञान (स्वर, व्यंजन, रस)", []),
        ("प्रत्यय", []),
        ("समास", []),
        ("मुहावरे और लोकोक्तियाँ", []),
        ("अनेक शब्दों के लिए एक शब्द", []),
        ("उचित शब्द से दिए गए रिक्त स्थान की पूर्ति", []),
        ("पर्यायवाची शब्द, विलोम शब्द, शब्द युग्म, लिंग परिवर्तन, वचन परिवर्तन आदि", []),
        ("वर्ण, वर्तनी और उच्चारण", []),
        ("वाक्य-क्रम व्यवस्थापन", []),
        ("उपसर्ग और प्रत्यय", []),
        ("विपरीतार्थक शब्द", []),
        ("संधि तथा संधि-विच्छेद", []),
        ("अनेकार्थक शब्द", []),
    ]),
    ("ENGG_APTITUDE", "Engineering Aptitude", [
        (name, []) for name in [
            "General Principles of Design and Drawing", "Engineering Materials", "Basics of Thermodynamics",
            "Water Resources and Conservation Processes", "Basics of Project Management",
            "Industrial Safety and Safety Standards", "Information and Communication Technologies (ICT)",
            "Basics of Artificial Intelligence and Robotics", "Types of Machinery Maintenance", "Green Energy",
            "Basics of Measurement & Instrumentation", "Energy Conversion Principles", "Disaster Management",
            "Ethics and Values in Engineering Profession", "Quality Control", "Intellectual Property Rights",
            "Human Health and Sanitation", "Handling & Storage of Products", "Climate Change",
            "Production & Construction", "Recent Developments in Applied Sciences",
            "Role of Science & Technology in Daily Life",
        ]
    ]),
    ("UP_GS", "General Studies (UPPSC Mains)", [
        ("Indian Polity, Economy & Culture", [
            "Constitution, Fundamental Rights and Duties, DPSPs, Union and State Governments, Judiciary",
            "Economic reforms, Five-Year Plans, Budget, Indian banking system",
            "Indian culture: art, literature, heritage, cultural institutions and festivals"]),
        ("Current National and International Important Events", [
            "Recent national and international events",
            "Political, economic, environmental and technological developments in India and the world"]),
        ("Indian Agriculture, Commerce & Trade", [
            "Agricultural policies, trends, challenges and reforms in India",
            "Indian commerce, industries and trade relations, export-import policies, GST and their impacts"]),
        ("Population, Ecology & Urbanization", [
            "Population growth, policies and control",
            "Ecological issues, environmental degradation, sustainable development, urbanization"]),
        ("General Science", [
            "Developments in science and technology in India and the world",
            "Basic concepts of physics, chemistry, biology and environmental science"]),
        ("Culture and Traditions of Uttar Pradesh", [
            "Cultural history, traditions and festivals of Uttar Pradesh",
            "Historical monuments, sites and cultural heritage of the state"]),
        ("Elementary Mathematics (Arithmetic, Algebra and Geometry)", [
            "Arithmetic: percentages, profit and loss, simple and compound interest, ratio and proportion",
            "Algebra: basic concepts and equations",
            "Geometry: area, perimeter and properties of shapes"]),
        ("History of India", [
            "Ancient, medieval and modern Indian history",
            "Freedom struggle, social reform movements and important historical events"]),
        ("World Geography & Indian Geography", [
            "Physical features of the world and India, climate, vegetation and natural resources",
            "Indian geography: states, capitals, rivers, mountains and natural resources"]),
        ("Indian National Movement", [
            "Key events and leaders of the Indian freedom struggle",
            "Movements, independence and their impact on modern India"]),
        ("Logical Reasoning", [
            "Logical reasoning, analytical ability and problem solving",
            "Pattern recognition, decision making and syllogisms"]),
    ]),
]

GATE_CORE = ["GA", "ENGG_MATH", "FARM_MACHINERY", "FARM_POWER", "SWCE", "IDE", "APE", "DFE"]
TECHNICAL = ["ENGG_MATH", "FARM_MACHINERY", "FARM_POWER", "SWCE", "IDE", "APE", "DFE", "RE", "SOM"]

STATE_SUBJECTS = TECHNICAL + ["GS"]

# Groups shown on the examinations page, in this order.
EXAM_CATEGORIES = [
    {"code": "GENERAL", "name": "General examinations",
     "description": "National examinations: GATE, ICAR, CWC and UPSC."},
    {"code": "STATE_AE", "name": "State AE examinations",
     "description": "Agricultural Engineering recruitment by state public service commissions."},
]

# Examinations listed in the order they appear within their category. An exam
# removed from this list is deactivated by the seed, never deleted.
EXAMINATIONS = [
    {
        "code": "GATE_AG",
        "category": "GENERAL",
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
        "syllabus_documents": [{
            "year": 2026,
            "title": "GATE 2026 Agricultural Engineering (AG) syllabus - IIT Guwahati",
            "url": "/syllabus/GATE_AG_2026_Syllabus.pdf",
            "source_note": "Official syllabus published by IIT Guwahati, organising institute for GATE 2026.",
        }],
    },
    {
        "code": "ICAR_PG",
        "category": "GENERAL",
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
        "code": "CWC_MT_TECH",
        "category": "GENERAL",
        "name": "CWC Management Trainee (Technical)",
        "short_name": "CWC MT (Technical)",
        "conducting_body": "Central Warehousing Corporation",
        "description": "Central Warehousing Corporation online test for Management Trainee (Technical), "
                       "advertisement No. CWC/1-Manpower/DR/Rectt/2024/01.",
        "subjects": ["BASIC_AGRI", "BIOTECH", "ENTOMOLOGY", "CHEMISTRY",
                     "GEN_AWARENESS", "ENGLISH", "REASONING_COMPUTER", "DATA_QUANT"],
        # Share of the 200-mark paper.
        "weightage": {"BASIC_AGRI": 15, "BIOTECH": 10, "ENTOMOLOGY": 15, "CHEMISTRY": 10,
                      "GEN_AWARENESS": 10, "ENGLISH": 12.5, "REASONING_COMPUTER": 12.5, "DATA_QUANT": 15},
        "patterns": [{
            "name": "CWC Management Trainee (Technical) online test",
            "effective_from_year": 2024,
            "duration_minutes": 150,
            "total_questions": 200,
            "total_marks": 200,
            "marking_scheme": "QUARTER_NEGATIVE",
            "blueprint": {
                "separately_timed": True,
                "sections": [
                    {"name": "Professional Knowledge", "questions": 100, "marks": 100, "duration_minutes": 70,
                     "subject_codes": ["BASIC_AGRI", "BIOTECH", "ENTOMOLOGY", "CHEMISTRY"],
                     "min_qualifying_percent": 60},
                    {"name": "General Awareness", "questions": 20, "marks": 20, "duration_minutes": 15,
                     "subject_codes": ["GEN_AWARENESS"]},
                    {"name": "English Language", "questions": 25, "marks": 25, "duration_minutes": 20,
                     "subject_codes": ["ENGLISH"]},
                    {"name": "Reasoning and Computer Aptitude", "questions": 25, "marks": 25,
                     "duration_minutes": 20, "subject_codes": ["REASONING_COMPUTER"]},
                    {"name": "Data Analysis & Interpretation and Quantitative Aptitude", "questions": 30,
                     "marks": 30, "duration_minutes": 25, "subject_codes": ["DATA_QUANT"]},
                ],
                "question_types": ["MCQ"],
                "mark_values": [1],
            },
            "is_verified": True,
            "source_note": "Taken from CWC advertisement No. CWC/1-Manpower/DR/Rectt/2024/01 (14.12.2024), "
                           "section C: pattern, syllabus and 1/4 penalty for wrong answers.",
        }],
        "syllabus_documents": [{
            "year": 2024,
            "title": "CWC recruitment advertisement 2024/01 (Management Trainee (Technical) syllabus on page 12)",
            "url": "/syllabus/CWC_2024_Advertisement.pdf",
            "source_note": "Official advertisement, Central Warehousing Corporation, 14.12.2024.",
        }],
    },
    {
        "code": "UPSC_IES",
        "category": "GENERAL",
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
    # ---- State AE examinations: add a new state by copying one of these ----
    {
        "code": "BPSC_AE",
        "category": "STATE_AE",
        "name": "Bihar PSC (BPSC) - Agricultural Engineering",
        "short_name": "BPSC AE",
        "conducting_body": "Bihar Public Service Commission",
        "description": "Agricultural Engineering posts recruited by BPSC. "
                       "Add the pattern from the current advertisement.",
        "subjects": STATE_SUBJECTS,
        "weightage": {},
        "patterns": [],
    },
    {
        "code": "RPSC_AE",
        "category": "STATE_AE",
        "name": "Rajasthan PSC (RPSC) - Agricultural Engineering",
        "short_name": "RPSC AE",
        "conducting_body": "Rajasthan Public Service Commission",
        "description": "Agricultural Engineering posts recruited by RPSC. "
                       "Add the pattern from the current advertisement.",
        "subjects": STATE_SUBJECTS,
        "weightage": {},
        "patterns": [],
    },
    {
        "code": "UPPSC_AE",
        "category": "STATE_AE",
        "name": "Uttar Pradesh PSC (UPPSC) - Agricultural Engineering",
        "short_name": "UPPSC AE",
        "conducting_body": "Uttar Pradesh Public Service Commission",
        "description": "UPPSC Assistant Engineer examination (advertisement A-9/E-1/2024). "
                       "Prelims is qualifying only and shortlists candidates for Mains; final selection is on "
                       "Mains. The Agricultural Engineering syllabus for Mains Papers I and II will be added "
                       "from the official notification.",
        "subjects": ["UP_GK", "GEN_HINDI", "ENGG_APTITUDE", "UP_GS"],
        "weightage": {},
        "patterns": [
            {
                "name": "Prelims",
                "effective_from_year": 2024,
                "duration_minutes": 120,
                "total_questions": 150,
                "total_marks": 300,
                "marking_scheme": "THIRD_NEGATIVE",
                "blueprint": {
                    "qualifying": True,
                    "sections": [
                        {"name": "General Knowledge", "questions": 25, "marks": 50, "subject_codes": ["UP_GK"]},
                        {"name": "General Hindi", "questions": 25, "marks": 50, "subject_codes": ["GEN_HINDI"]},
                        {"name": "Engineering Aptitude", "questions": 100, "marks": 200,
                         "subject_codes": ["ENGG_APTITUDE"]},
                    ],
                    "question_types": ["MCQ"],
                    "mark_values": [2],
                },
                "is_verified": False,
                "source_note": "From exam details supplied by the owner for advertisement A-9/E-1/2024 "
                               "(not yet checked against the official notification).",
            },
            {
                "name": "Mains Paper 1",
                "effective_from_year": 2024,
                "duration_minutes": 150,
                "total_questions": 125,
                "total_marks": 375,
                "marking_scheme": "THIRD_NEGATIVE",
                "blueprint": {
                    "contents": ["General Hindi", "Agricultural Engineering, Paper I (syllabus to be added)"],
                    "subject_codes": ["GEN_HINDI"],
                    "question_types": ["MCQ"],
                    "mark_values": [3],
                },
                "is_verified": False,
                "source_note": "From exam details supplied by the owner; the split of questions between "
                               "General Hindi and the engineering part was not given.",
            },
            {
                "name": "Mains Paper 2",
                "effective_from_year": 2024,
                "duration_minutes": 150,
                "total_questions": 125,
                "total_marks": 375,
                "marking_scheme": "THIRD_NEGATIVE",
                "blueprint": {
                    "contents": ["General Studies", "Agricultural Engineering, Paper II (syllabus to be added)"],
                    "subject_codes": ["UP_GS"],
                    "question_types": ["MCQ"],
                    "mark_values": [3],
                },
                "is_verified": False,
                "source_note": "From exam details supplied by the owner; the split of questions between "
                               "General Studies and the engineering part was not given.",
            },
        ],
    },
]

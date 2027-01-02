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


def general_studies(state_topic: tuple[str, list[str]]) -> list[tuple[str, list[str]]]:
    """General Studies topics shared by state exams (from the UPPSC AE Mains syllabus), with one
    topic on the state itself."""
    return [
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
        state_topic,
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
    ]


# Subjects are shared across examinations. Each entry is (code, name, topics) or
# (code, name, topics, description); each topic is (name, [subtopics]).
SUBJECTS = [
    ("GA", "General Aptitude", [
        ("Verbal Aptitude", ["Synonyms and antonyms", "One-word substitution and vocabulary", "Idioms and phrases",
                             "Spelling", "Grammar and error spotting", "Sentence improvement",
                             "Active and passive voice", "Fill in the blanks and cloze",
                             "Sentence and paragraph arrangement"]),
        ("Quantitative Aptitude", ["Number series", "Approximation and simplification", "Profit, loss and discount",
                                   "Averages", "Ages", "Simple and compound interest", "Time, speed and distance",
                                   "Time and work, pipes and cisterns", "Mixtures and alligation", "Partnership",
                                   "Percentages and ratio", "Quadratic equations and inequalities", "Mensuration",
                                   "Permutations and probability", "Number system, HCF and LCM", "Algebra",
                                   "Geometry", "Trigonometry", "Statistics", "Data interpretation"]),
        ("Analytical Aptitude", ["Number and letter series", "Analogy", "Classification (odd one out)",
                                 "Coding-decoding", "Blood relations", "Syllogisms", "Mathematical operations",
                                 "Alphabet and word arrangement", "Direction sense", "Order and ranking",
                                 "Clocks and calendars", "Seating arrangement and puzzles", "Coded inequalities",
                                 "Statements and conclusions", "Venn diagrams and counting"]),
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
            "Rainwater harvesting", "Check dams and farm ponds", "Remote sensing and GIS applications"]),
        ("River Morphology", ["Kosi river", "Brahmaputra river"]),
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
    # ---- CWC Assistant Manager (Technical), Post Code 02: Professional/Subject Knowledge syllabus ----
    ("CWC_PROF", "Professional Knowledge (Warehousing, Food Processing and Storage)", [
        ("Agricultural Process Engineering & Storage Systems", [
            "Engineering properties of agricultural produce", "Drying and moisture management",
            "Cleaning, grading and material handling", "Processing of cereals, pulses and oilseeds",
            "Storage systems: godowns, silos, controlled and modified atmosphere storage", "Packaging"]),
        ("Food Engineering & Preservation", [
            "Heat and mass transfer (basic concepts)",
            "Food preservation by cooling, freezing, refrigeration and cold storage",
            "Pasteurization and sterilization", "Water activity and food storage principles"]),
        ("Food Chemistry & Nutrition", [
            "Carbohydrates, proteins, lipids and enzymes", "Chemical and biochemical changes during storage and processing",
            "Food quality parameters and deterioration"]),
        ("Food Microbiology & Pest Control", [
            "Microorganisms associated with food grains", "Microbial growth and food spoilage",
            "Storage fungi and mycotoxins", "Food-borne pathogens", "Fumigation principles",
            "Stored grain pests, rodent control, IPM, pesticide application, dosage and safety"]),
        ("General Biology & Biotechnology", [
            "Biomolecules, enzymes, microorganisms, microbial growth and nutrition",
            "Basic genetics and molecular biology",
            "Biotechnology in food preservation, grain quality, pest management and storage"]),
        ("Grain Storage, Quality Control & Chemical Preservation", [
            "Quality inspection and grading of food grains", "Sampling, moisture determination and grain standards",
            "Storage losses and scientific storage practices", "Pre-monsoon and post-monsoon prophylactic treatment",
            "Fumigation practices, chemicals and dosage", "Quality control measures in warehouses"]),
    ]),
    # ---- CWC Management Trainee (Technical), advertisement CWC/1-Manpower/DR/Rectt/2024/01, page 12. The exam now
    # follows the Assistant Manager (Technical) syllabus above; these subjects keep their questions. ----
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
    # ---- ICAR AIEEA PG subject papers (Agronomy, Plant Sciences, Dairy, Food Science...), used as CWC MT
    # practice: questions outside the CWC syllabus are filed here, so CWC mocks do not draw them. ----
    ("PLANT_SCI", "Plant Sciences", [
        ("Genetics", []), ("Plant Breeding", []), ("Seed Science and Technology", []),
        ("Plant Physiology", []), ("Biochemistry", []), ("Nematology", []),
    ]),
    ("DAIRY_SCI", "Dairy Science and Technology", [
        ("Milk Chemistry and Composition", []), ("Dairy Microbiology", []), ("Milk Processing", []),
        ("Dairy Products Technology", []), ("Dairy Engineering", []), ("Dairy Quality and Standards", []),
    ]),
    ("FOOD_SCI", "Food Science and Technology", [
        ("Food Chemistry and Nutrition", []), ("Food Microbiology", []), ("Food Processing and Preservation", []),
        ("Technology of Food Products", []), ("Food Quality, Safety and Packaging", []),
    ]),
    ("AGRI_SCI", "General Agricultural Science", [
        ("Soil Science", []), ("Agrometeorology", []), ("Statistics and Mathematics", []),
        ("Environmental Science", []), ("General Science", []),
    ]),
    # Aptitude tests of the CWC paper: the advertisement gives no topic list for these.
    ("GEN_AWARENESS", "General Awareness", [
        ("History", []), ("Geography", []), ("Indian Polity", []), ("Economy and Government Schemes", []),
        ("General Science", []), ("Art, Culture and Festivals", []), ("Sports", []),
        ("Awards, Books and Personalities", []),
    ]),
    ("ENGLISH", "English Language", [("Verbal Ability", [])]),
    ("REASONING_COMPUTER", "Reasoning and Computer Aptitude", [("Reasoning", []), ("Computer Aptitude", [
        "Computer fundamentals and hardware", "Software and operating systems", "MS Office",
        "Internet, networking and security", "Number systems and logic", "Databases and programming basics"])]),
    ("DATA_QUANT", "Data Analysis & Interpretation and Quantitative Aptitude", [
        ("Quantitative Aptitude", []), ("Data Analysis and Interpretation", [])]),
    # ---- Additional subjects for ICAR / BPSC / state exams (not in the GATE AG syllabus) ----
    ("RE", "Renewable Energy and Rural Electrification", [
        ("Solar Energy", []),
        ("Biomass and Biogas", []),
        ("Wind Energy", []),
        ("Electrical Machines and Rural Electrification", []),
        ("Hydro, Tidal, Ocean and Hydrogen Energy", ["Small hydro power", "Tidal and wave energy",
                                                     "Ocean thermal energy conversion",
                                                     "Magnetohydrodynamic power generation",
                                                     "Hydrogen energy and fuel cells"]),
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
    ("UP_GS", "General Studies (UPPSC Mains)", general_studies(
        ("Culture and Traditions of Uttar Pradesh", [
            "Cultural history, traditions and festivals of Uttar Pradesh",
            "Historical monuments, sites and cultural heritage of the state"]))),
    # ---- BPSC: Bihar Agriculture Service Category-2 (Agri. Engg.), official syllabus 2024 ----
    ("BR_AE_P1", "Agricultural Engineering Paper 1 (BPSC)", [
        ("Fluid Mechanics", [
            "Velocity distribution in fluid flow", "Friction factor", "Reynolds number relationship",
            "Bernoulli's equation", "Fluid flow measurement"]),
        ("Hydraulic Machines and Soil Mechanics", [
            "Hydraulic machines", "Engineering properties of soil", "Soil hydraulics", "Stress distribution",
            "Compressibility", "Active and passive earth pressure", "Stability of slope",
            "Bearing capacity of soils", "Foundation"]),
        ("Irrigation", [
            "Impact of irrigation on human environment",
            "Measurement of irrigation water - weirs, notches, flumes and orifices",
            "Design of irrigation field channels and lining", "Water requirement of crops",
            "Soil-water movement and constants", "Depth, frequency and efficiencies of irrigation",
            "Surface irrigation methods - their merits and demerits"]),
        ("Drainage", [
            "Objectives of drainage", "Drainage problems of the state",
            "Pump characteristics and selection of pumps", "Drainage coefficient", "Hydraulic conductivity",
            "Surface and subsurface drainage systems", "Mole drains, interceptor drains and outlets",
            "Economic aspects of drainage"]),
        ("Groundwater and Wells", [
            "Occurrence of groundwater", "Surface and subsurface flow of water", "Groundwater movement",
            "Recharge wells", "Well drilling and construction methods",
            "Selection and installation of well screen, gravel pack",
            "Development and completion of water wells", "Tube well testing procedure"]),
        ("Land Development and Water Resources Planning", [
            "Land capability classification", "Land evaluation", "Land use planning",
            "Cost estimation of earth moving machinery",
            "Reclamation of problem areas - saline, alkali, sodic and waterlogged soils",
            "Planning and design of irrigation and drainage systems",
            "Conjunctive use of surface and subsurface water resources"]),
        ("Surveying", [
            "Chain surveying", "Plane table surveying", "Levels and levelling", "Theodolite traversing",
            "Contour and contouring", "Measurement of area and volumes"]),
        ("Strength of Materials and Engineering Materials", [
            "Types of loads and stresses", "Shear distribution", "Analysis of forces and design of trusses and beams",
            "Common engineering materials and their physical and engineering properties"]),
        ("Hydrology", [
            "Hydrologic cycle", "Rainfall and its measurement", "Estimation of infiltration",
            "Evaporation and evapotranspiration", "Factors affecting runoff and its measurement",
            "Rating curve", "Cook's method", "SCS method", "Curve number", "Hydrograph",
            "Base flow separation", "Flood routing", "Introduction to watershed management and planning"]),
        ("Dryland Farming", [
            "Analysis of rainfall data for dryland farming", "Rainfall probability", "Soil moisture stress",
            "Climate-yield relationship", "Methods of reducing moisture loss from soil"]),
        ("Soil and Water Conservation", [
            "Principles and mechanics of erosion", "Measurement and estimation of soil loss",
            "Agronomical and mechanical/engineering measures to control erosion", "Diversion ditches",
            "Vegetative waterways", "Outlets and their designs", "Terraces",
            "Gully control structures - drop, drop inlet and chute spillways", "Grassed waterways",
            "Introduction to water harvesting techniques", "Hydraulic jump and its application",
            "H-flume, weirs and Parshall flume", "Functional requirement of erosion control structures, models",
            "Planning, design and layout of soil and water conservation structures"]),
    ]),
    ("BR_AE_P2", "Agricultural Engineering Paper 2 (BPSC)", [
        ("Engineering Mechanics and Thermodynamics", [
            "Force systems", "Moment of inertia", "Free body diagram and equilibrium of forces",
            "Thermodynamic properties, systems, gas laws, thermodynamic laws, cycles"]),
        ("Farm Power and Renewable Energy", [
            "Sources of farm power", "Conventional and non-conventional energy sources",
            "Renewable energy sources - solar and wind energy and their application",
            "Baling of biomass and briquetting methods", "Renewable energy devices - gasifiers and biogas plant",
            "Classification of tractors and IC engines", "Engine systems, construction, components and IC engine fuels",
            "Tractor systems and controls - transmission, hydraulic and steering systems, tractor power outlets",
            "Tractor chassis mechanics and design", "Repair and maintenance of engine and tractor"]),
        ("Workshop Technology", [
            "Types of welding", "Shaping and milling techniques and equipment"]),
        ("Farm Machinery", [
            "Objectives of farm mechanization", "Classification, principles and selection of farm machines",
            "Primary and secondary tillage equipment", "Forces acting on tillage tools and draft measurement",
            "Sowing, planting and transplanting equipment - calibration and adjustments",
            "Crop harvesting machinery", "Weed control and plant protection equipment - sprayers and dusters",
            "Threshing machines and types of threshers",
            "Selection and management of farm machines for optimum performance",
            "Principles of fruit harvesting tools and machines", "Testing of farm machines",
            "Farm machinery management"]),
        ("Factory Management", [
            "Factory acts", "Factory location and layout", "Production procedure",
            "Quality control and standardisation"]),
        ("Food Processing Engineering", [
            "Importance of food processing and methods",
            "Physical, rheological and thermal properties of foods and their importance in designing processing machines",
            "Post-harvest processing of cereals, pulses and oilseeds",
            "Size reduction - power requirement (Rittinger's, Kick's and Bond's equations), methods and machines",
            "Theory of separation and types of separators", "Mixing and material handling devices",
            "Design considerations, capacity and power requirements"]),
        ("Grain Drying and Storage", [
            "Grain moisture and its measurement", "Grain drying theory and methods",
            "Grain dryers - drum, freeze and tray dryers; performance", "Types of spoilage and their causes",
            "Storage losses", "Moisture and temperature changes in stored grain", "Cooling",
            "Refrigeration load calculations", "Functional requirements of grain storage structures",
            "Grain pressure theories", "Traditional storage structures", "Bag and bulk storage systems",
            "Design of silos", "Controlled and modified atmosphere storage of fruits and vegetables"]),
        ("Heat Transfer", [
            "Steady state heat transfer by conduction, convection and radiation",
            "Estimation of heat transfer coefficients for flow on simple surfaces",
            "Design of double pipe, tubular and plate heat exchangers", "Effectiveness of heat exchangers"]),
        ("Dairy and Food Engineering", [
            "Equipment for pasteurization, homogenization, sterilization, filling and packing of milk",
            "Design of double pipe and plate heat exchangers", "Methods of food preservation",
            "Proximate analysis of food products", "Food dehydration and freezing",
            "Food quality concept and control", "Food laws and regulations",
            "Food standards - BIS, AGMARK, PFA, FPO, CAC, GMP, HACCP and ISO series"]),
        ("Machine Design and Farm Structures", [
            "Meaning and phases of machine design, design considerations", "Farmstead planning",
            "Farm roads, fences and gates", "BIS standards for dairy, poultry and other farm structures",
            "Design, construction and cost estimation of farm structures"]),
    ]),
    ("BR_HINDI", "General Hindi (BPSC)", [
        ("सरल हिन्दी में अपने भावों को स्पष्टतः और शुद्ध-शुद्ध व्यक्त करने की सामान्य क्षमता", []),
        ("परिचित विषयों पर सीधी-सादी हिन्दी की सहज बोध शक्ति", []),
        # The question types of the BPSC General Hindi paper (sample paper 2023), in paper order.
        ("वाक्य शुद्धि (शुद्ध वाक्य का चयन)", []),
        ("वाक्य में अशुद्ध अंश की पहचान", []),
        ("शब्दार्थ (रेखांकित शब्द का अर्थ)", []),
        ("वाक्यांश के लिए एक शब्द", []),
        ("तत्सम और तद्भव शब्द", []),
        ("मुहावरे", []),
        ("शुद्ध वर्तनी", []),
    ], "इस पत्र का स्तर वही होगा, जो बिहार विद्यालय परीक्षा समिति की दसवीं (माध्यमिक) की परीक्षा में चौथे वर्ग से "
       "लगातार हिन्दी का अध्ययन करने वाले परीक्षार्थियों के लिये अभिप्रेत हिन्दी का है। (Class 10 standard of the "
       "Bihar School Examination Board.)"),
    ("BR_GK", "General Knowledge (BPSC)", [
        ("Current events (सामयिक घटनाएँ)", []),
        ("Indian history and culture", []),
        ("Geography", []),
        ("Bihar General Knowledge", []),
    ], "General knowledge including current events, with questions on Indian history, culture and geography that "
       "a candidate can answer without special study."),
    # ---- RPSC: Assistant Agriculture Engineer (Agriculture Department), official syllabus ----
    ("RJ_SURVEY", "Surveying, Levelling and Land Development (RPSC)", [
        ("Surveying", ["Linear measurements", "Surveying devices and methods", "Total Station survey"]),
        ("Land Development", ["Land grading and levelling", "Contouring and terracing", "Earth work estimation"]),
    ]),
    ("RJ_SWC", "Soil and Water Conservation (RPSC)", [
        ("Hydrology", ["Precipitation", "Hydrologic cycle", "Point rainfall analysis", "Frequency analysis"]),
        ("Watershed", [
            "Definition and concept", "Agricultural watersheds", "Prediction of peak runoff",
            "Factors affecting runoff", "Hydrograph", "Unit and instantaneous unit hydrographs"]),
        ("Erosion", [
            "Types of erosion and factors associated with erosion",
            "Assessment of actual annual soil loss and its impact on agricultural production and productivity",
            "Mechanics of wind and water erosion"]),
        ("Erosion Control", [
            "Erosion control on various classes of land - contour cultivation, strip cropping, terracing, "
            "afforestation, pastures",
            "Role of vegetation in soil and water conservation", "Grassed waterway and its design",
            "Gully control including permanent structures - chute, drop and drop inlet spillways",
            "Retards and stream bank erosion", "Wind erosion control"]),
        ("Water Harvesting", ["Khadin, Tanka, Nadi and Anicut"]),
        ("Programmes and Institutes in Rajasthan", [
            "Integrated Watershed Development Program (IWDP)", "Desert Development Program (DDP)",
            "Indian Institute of Soil and Water Conservation Research and Training",
            "Central Arid Zone Research Institute (CAZRI)", "Regional Remote Sensing Center"]),
    ]),
    ("RJ_IDE", "Irrigation and Drainage (RPSC)", [
        ("Irrigation", [
            "Soil-water-plant relationship", "Water requirements of crops and irrigation scheduling",
            "Direct and indirect methods of soil moisture measurement", "Measurement of irrigation water",
            "Water conveyance and control, design of field channels", "Design of irrigation methods",
            "Irrigation efficiencies"]),
        ("Drainage", [
            "Benefits of drainage", "Surface drainage", "Drainage of flat and sloping lands",
            "Design and layout of surface and subsurface drains", "Depth and spacing of drains, drainage outlets",
            "Installation of drains and drainage wells", "Rajasthan Agricultural Drainage Program (RAJAD)",
            "Vertical drainage and bio-drainage"]),
        ("Pumps", [
            "Construction and performance characteristics", "Selection, installation, working principle and maintenance",
            "Centrifugal, turbine, submersible, propeller, jet and air-lift pumps"]),
        ("Water Resources Development and Management", [
            "Water resources of Rajasthan", "Surface water and groundwater", "Canal irrigation",
            "Command Area Development (CAD)", "On Farm Development (OFD) works", "Aquifer parameters",
            "Hydraulics of wells - steady and unsteady flow", "Well log, construction of wells, well development"]),
    ]),
    ("RJ_FPM", "Farm Power and Machinery (RPSC)", [
        ("IC Engines", [
            "Classification of IC engines, engine terminology", "Otto, diesel and dual cycles", "Engine components",
            "Fuel properties and fuel supply system", "Lubricants and lubrication system", "Cooling system",
            "Governing system"]),
        ("Tractors", [
            "Types of tractors", "Clutch and brakes", "Power transmission system", "Hydraulic system",
            "Steering system and three-point linkage", "Traction theory", "Mechanics of tractor chassis",
            "C.G. determination", "Tyres", "Selection of tractors"]),
        ("Farm Machinery", [
            "Scope of farm mechanization",
            "Sub Mission on Agricultural Mechanization (SMAM), Custom Hiring Centers (CHC) in Rajasthan",
            "Tillage and its objectives, primary and secondary tillage equipment, rotary tillers, ploughing methods",
            "Sowing and planting methods and equipment, calibration", "Interculture operations and weeders",
            "Plant protection methods, nozzles and spray pattern, selection and calibration of sprayers and dusters",
            "Forage, grain and root crop harvesting machinery", "Threshing methods, threshers and their performance"]),
        ("Farm Machinery Management", [
            "Types of farm implements", "Measurement of draft", "Field capacity and field efficiency",
            "Power requirement", "Cost analysis of farm power and equipment",
            "Simple numerical problems on engines, tractors and farm machinery"]),
    ]),
    ("RJ_PROC", "Agricultural Processing (RPSC)", [
        ("Food Processing in Rajasthan", [
            "Importance and development of food processing in Rajasthan", "Food Processing Policy of Rajasthan",
            "Processing of millets and seed spice crops grown in Rajasthan"]),
        ("Unit Operations", [
            "Material handling equipment", "Separation based on size, shape and surface characteristics",
            "Size reduction machinery and theories",
            "Milling of rice, maize, wheat, oilseeds and pulses", "Parboiling of wheat and paddy"]),
        ("Heat Transfer, Drying and Evaporation", [
            "Heating and cooling of food products", "Modes of heat transfer and types of heat exchangers",
            "Psychrometric chart and its application in drying", "EMC and its determination",
            "Principles of drying, drying equipment, water activity", "Types of evaporators, steam economy",
            "Refrigeration and cooling load calculation"]),
        ("Storage and Preservation", [
            "Grain storage structures, theory and design requirements",
            "Principles of food preservation and thermal processing"]),
    ]),
    ("RJ_ELEC_HOUSING", "Farm Electrification and Rural Housing (RPSC)", [
        ("Farm Electrification", [
            "Selection, installation and care of electric motors and starters on farms",
            "Types of wiring, selection of wire sizes based on BIS", "Rural electrification program in Rajasthan"]),
        ("Rural Housing", [
            "Building materials and their properties", "Design of beams, slabs, columns and foundations",
            "Planning and design of rural houses", "Dairy barn and poultry layout", "Village roads",
            "Drainage system, waste disposal, sanitary structures", "Materials and cost estimation in construction"]),
    ]),
    ("RJ_RE", "Renewable Energy (RPSC)", [
        ("Solar Energy", [
            "Importance and development of renewable energy sources in Rajasthan",
            "Solar radiation and its measurement", "Solar energy conversion processes",
            "Solar cooker, water heater, dryer, refrigeration and air conditioner",
            "Solar cells and photovoltaic (PV) systems"]),
        ("Bio-energy", [
            "Bio-energy production, conversion and utilization", "Biogas technology and mechanism",
            "Types and design of biogas plants, slurry utilization",
            "Biomass conversion to solid, liquid and gaseous fuels - gasifiers, briquettes, ethanol, biodiesel, cook stoves"]),
        ("Wind Energy", [
            "Basics of wind energy conversion", "Types of windmills",
            "Windmills for water pumping and electricity generation"]),
    ]),
    ("RJ_GS", "General Studies (Rajasthan)", general_studies(
        ("History, Culture and Geography of Rajasthan", [
            "History, art, culture, traditions and heritage of Rajasthan",
            "Geography, natural resources and economy of Rajasthan"]))),
    # ---- ICAR Technical Assistant (T-3) / Senior Technical Assistant (T-4), ASRB Centralized Combined
    # Examination 2026: General Agriculture (Prelims, Paper I) and Workshop Staff (Agricultural Engineering)
    # Mains (Paper II), from the ICAR syllabus OM TS-19(6)/2024-Estt.IV dated 28.09.2026. ----
    ("TA_GEN_AGRI", "General Agriculture (ICAR T-3/T-4)", [
        ("Agro-ecosystems, Crops and Crop Protection", [
            "Agronomic principles and practices, agro-meteorology",
            "Dryland farming and agroforestry",
            "Soil testing and fertility management",
            "Integrated farming systems, climate change and its impact on Indian agriculture",
            "Cereals, pulses, oilseeds, forage and horticultural crops",
            "Plant breeding, seed production, tissue culture and plant propagation",
            "Major crop diseases and their management, weeds and their management"]),
        ("Animal Science and Fisheries", [
            "Animal breeding, animal cloning and basics of animal health",
            "Livestock, poultry, duckery and small ruminants, bee keeping",
            "Fresh water and marine fish resources"]),
        ("Farm Machinery, Post-harvest Technology and Agri-business", [
            "Farm machinery, agri-energy, ergonomics and women-friendly equipment",
            "Post-harvest technology",
            "Information and communication technologies in agriculture",
            "Agri-business, socio-economic aspects, types and systems of farming",
            "Agricultural price policy and crop insurance"]),
        ("Agricultural Institutions, Extension and Regulation", [
            "Role of ICAR, NAARM, agricultural universities and KVKs",
            "Indigenous knowledge, NGOs, self-help groups and co-operatives, human resource development",
            "New Education Policy 2020",
            "Seed Act 1966, PPV&FR Act 2001, Biodiversity Act 2002, Insecticides Act 1968, Plant Quarantine Order 2003"]),
    ]),
    ("TA_AGRI_MAINS", "Field/Farm and Laboratory Technician (Agriculture) - ICAR T-3/T-4 Mains", [
        ("Ecology, Environment and Climate Change", [
            "Ecology, natural resources and their sustainable management",
            "Physical and social environment, agro-ecology and crop distribution",
            "Environmental pollution and hazards to crops, animals and humans",
            "Climate change, greenhouse effect and international conventions",
            "Remote sensing, GIS and drones in agriculture"]),
        ("Agronomy, Cropping and Farming Systems", [
            "Cropping patterns in agro-climatic zones and high-yielding varieties",
            "Cropping and farming systems, organic and precision farming",
            "Package of practices of cereals, pulses, oilseeds, fibre, sugar, commercial and fodder crops",
            "Weeds and their management",
            "Dryland agriculture and rainfed farming"]),
        ("Agroforestry and Forestry", [
            "Agroforestry systems and silviculture",
            "Forest ecology, forest mensuration and wildlife management",
            "Social forestry, plantations, forest products and propagation of forest plants",
            "Conservation of forest flora and fauna"]),
        ("Soil Science and Water Management", [
            "Soil physical, chemical and biological properties; soil formation and soils of India",
            "Essential plant nutrients, soil fertility, soil testing and fertilizer recommendation",
            "Integrated nutrient management and biofertilizers",
            "Nitrogen, phosphorus and potassium use efficiency",
            "Problem soils and their reclamation; soil and greenhouse gas emission",
            "Soil conservation and integrated watershed management",
            "Water-use efficiency, irrigation scheduling, drip and sprinkler irrigation",
            "Drainage of water-logged soils, irrigation water quality and irrigation projects in India"]),
        ("Agricultural Economics and Extension", [
            "Farm management, farm planning, resource use and budgeting",
            "Agricultural marketing, price policy, co-operatives and crop insurance",
            "Agricultural extension, evaluation and training programmes",
            "Socio-economic survey; KVKs, NGOs and self-help groups"]),
        ("Agricultural Engineering", [
            "Farm power and machinery", "Soil and water conservation, irrigation and drainage engineering",
            "Agricultural structures and food processing", "Renewable energy and agricultural automation"]),
        ("Genetics, Plant Breeding and Biotechnology", [
            "Cell structure, cell cycle and genetic material",
            "Laws of heredity, linkage, crossing over and chromosomal aberrations",
            "Polyploidy, mutation, sterility, incompatibility and cytoplasmic inheritance",
            "History of plant breeding, origin of crops and genetic resources",
            "Breeding methods, heterosis, wide hybridization and resistance breeding",
            "Recombinant DNA, molecular markers, GM crops, CRISPR-Cas9 and genome editing",
            "Doubled haploids, apomixis, genomic selection, speed breeding, tissue culture and bioinformatics"]),
        ("Seed Science and Intellectual Property", [
            "Seed production and processing", "Seed certification, testing and storage",
            "DNA fingerprinting and seed registration; public and private seed sector",
            "Intellectual property rights and WTO issues"]),
        ("Plant Physiology and Biochemistry", [
            "Plant nutrition, absorption and translocation; soil-water-plant relationship",
            "Enzymes, plant pigments, photosynthesis (C3, C4, CAM) and respiration",
            "Carbohydrate, protein and fat metabolism",
            "Growth and development, photoperiodism, vernalization and plant growth substances",
            "Seed development, germination and dormancy",
            "Stress physiology: drought, salt and water logging"]),
        ("Horticulture", [
            "Fruits and plantation crops", "Vegetables and spices",
            "Flower crops, commercial floriculture and landscaping",
            "Protected cultivation and hi-tech horticulture",
            "Post-harvest technology and value addition of fruits and vegetables",
            "Medicinal and aromatic plants; fruits and vegetables in human nutrition"]),
        ("Plant Protection", [
            "Diagnosis and economic importance of pests and diseases",
            "Classification of pests and diseases and their management; integrated pest and disease management",
            "Storage pests and their management",
            "Biological control, epidemiology and forecasting",
            "Plant quarantine; pesticides, formulations and modes of action"]),
        ("Food Science, Nutrition and Food Security", [
            "Food science: physical, chemical and biological make-up of food",
            "Food processing, preservation, packaging and quality control",
            "Food microbiology, food chemistry and food safety",
            "Functional foods, sustainability and AI in food systems",
            "Food production and consumption trends, food security, PDS and food policies",
            "Nutrition, malnutrition and national dietary guidelines"]),
    ]),
    ("TA_AE_MAINS", "Workshop Staff (Agricultural Engineering) - ICAR T-3/T-4 Mains", [
        ("Engineering Mathematics", [
            "Elementary statistics and theory of probability", "Differential and integral calculus",
            "Linear algebra and Fourier series", "Differential equations", "Vector algebra and vector calculus",
            "Elementary numerical analysis"]),
        ("Electric Motors, Instruments, Computers and Power Distribution", [
            "Electric motors: types, performance, selection, installation and maintenance",
            "Measuring instruments", "Fundamentals of computers", "Power distribution"]),
        ("Thermodynamics, Fluid Mechanics and Theory of Machines", [
            "Thermodynamic principles", "Fluid mechanics", "Theory of machines"]),
        ("Soil Mechanics, Engineering Mechanics and Strength of Materials", [
            "Soil mechanics and soil classification", "Compaction and shear strength of soils",
            "Engineering mechanics", "Strength of materials"]),
        ("Farm Machinery, Farm Power and Energy", [
            "Farm mechanization and its role in productivity and profitability of Indian agriculture",
            "Analysis of forces, design and production of farm machinery and power units",
            "Mechanics of tillage and traction",
            "Repair and maintenance of farm machines and equipment",
            "Farm engines, tractors and power tillers",
            "Tractor stability and operator's comfort",
            "Field capacity and cost analysis",
            "Test codes and procedure", "Safety and ergonomic principles",
            "Role of energy in economic development; solar, wind and bio-energy",
            "Biogas plants and gasifiers", "Biofuels from biomass",
            "Collection, characterization and storage of biomass",
            "Solar cookers and solar refrigerators"]),
        ("Agricultural Processing and Food Engineering", [
            "Biochemical and engineering properties of biological materials",
            "Quality control and safety of raw and finished products",
            "Drying, milling, separation and storage of agricultural produce and by-products",
            "Material handling equipment and operations", "Farmstead planning",
            "Heating and cooling load calculation", "Seed processing practices and equipment",
            "Food preservation methods and product development", "Refrigeration and air conditioning, cold stores",
            "Waste management", "Cost analysis, food processing plant layout and feasibility reports"]),
        ("Soil and Water Engineering", [
            "Surveying and levelling", "Hydrology", "Water resources in India and efficiency in water use",
            "Irrigation systems and equipment, water conveyance and its efficiency",
            "Soil-plant-water relationship", "Evaporation and water requirement of crops",
            "Water harvesting, farm ponds and reservoirs", "Command area development",
            "Land use capability classification", "Groundwater development, wells and pumping equipment",
            "Soil erosion and its control", "Land shaping and grading equipment and practices",
            "Hydraulic structures", "Drainage of irrigated and humid areas",
            "Salt balance and reclamation of saline and alkaline soils"]),
    ]),
    # ICAR T-3/T-4 Mains functional groups B, C and D: chapters as in the official syllabus.
    ("TA_ANSCI_MAINS", "Field/Farm and Laboratory Technician (Animal Science) - ICAR T-3/T-4 Mains", [
        ("Animal Nutrition", [
            "Food energy partitioning and calorimetry", "Protein nutrition and energy-protein relationships",
            "Major and trace minerals", "Feed additives",
            "Fodder conservation, feed storage and feed processing; anti-nutritional factors",
            "Ruminant nutrition, nutrient requirements and balanced rations", "Swine nutrition", "Poultry nutrition"]),
        ("Animal Physiology", [
            "Blood and circulation", "Respiration", "Excretion", "Endocrine glands",
            "Growth and animal production", "Physiology of milk production, reproduction and digestion",
            "Environmental physiology and animal behaviour"]),
        ("Animal Reproduction", [
            "Reproductive physiology and oestrous cycle", "Semen quality, preservation and artificial insemination",
            "Pregnancy, parturition and infertility"]),
        ("Livestock Production and Management", [
            "Commercial dairy farming and herd management", "Commercial meat, egg and wool production",
            "Management under drought, flood and natural calamities"]),
        ("Genetics and Animal Breeding", [
            "Animal genetics and Mendelian inheritance", "Population genetics applied to animal breeding",
            "Breeds of livestock and poultry; breeding systems and selection"]),
        ("Animal Husbandry Extension", [
            "Extension methods and transfer of technology", "Animal husbandry programmes for rural development"]),
        ("Anatomy, Pharmacology and Hygiene", [
            "Histology and histological techniques", "Embryology", "Bovine anatomy", "Anatomy of fowl",
            "Pharmacology and therapeutics", "Veterinary hygiene: water, air and housing"]),
        ("Animal Diseases", [
            "Infectious diseases of livestock and poultry", "Deficiency diseases",
            "Non-specific conditions and neurological disorders", "Immunization of animals",
            "Anaesthesia and surgery", "Disease investigation techniques"]),
        ("Veterinary Public Health", ["Zoonoses", "Epidemiology", "Veterinary jurisprudence"]),
        ("Milk and Milk Products Technology", ["Market milk", "Milk products technology"]),
        ("Meat Hygiene and Technology", [
            "Meat hygiene, slaughter and inspection", "Meat technology and preservation",
            "Slaughterhouse by-products", "Poultry products technology", "Rabbit and fur animal farming; wool"]),
    ]),
    ("TA_FISH_MAINS", "Field/Farm and Laboratory Technician (Fisheries Science) - ICAR T-3/T-4 Mains", [
        ("Aquaculture", [
            "Aquaculture systems and candidate species", "Freshwater, brackishwater and marine culture practices",
            "Integrated, cage, sewage-fed and recirculating systems", "Farm design and pond management"]),
        ("Fish Breeding and Seed Production", [
            "Maturity, breeding seasons and broodstock", "Induced breeding and hatchery management",
            "Nursery rearing, seed transport and live food"]),
        ("Ornamental Fish Farming and Aquarium Management", []),
        ("Fish Genetics and Biotechnology", []),
        ("Fish Nutrition and Feed Technology", []),
        ("Fish Diseases Management", []),
        ("Inland Fisheries", []),
        ("Marine Fisheries", []),
        ("Aquatic Ecology and Plankton", []),
        ("Soil and Water Chemistry", []),
        ("Taxonomy of Finfishes and Shellfishes", []),
        ("Fishery Biology", []),
        ("Fishing Crafts and Gears", []),
        ("Fish Processing, Products and By-products", []),
        ("Fisheries Economics, Extension, Policy, Marketing and Trade", []),
    ]),
    ("TA_HOMESCI_MAINS", "Field/Farm and Laboratory Technician (Home Science / Community Science) - ICAR T-3/T-4 Mains", [
        ("General Agriculture and Environment", []),
        ("Human Nutrition and Food Science", [
            "Food groups, nutrients and nutritive value of foods", "Food processing and preservation",
            "Meal planning and diet therapy", "Community nutrition, food laws and programmes"]),
        ("Child and Human Development", [
            "Prenatal development and care of mother and new-born", "Childhood, adolescence and early childhood education",
            "Marriage, family dynamics and family welfare programmes"]),
        ("Family Resource Management and Housing", [
            "Management process and work simplification", "Housing, interior design and home furnishing",
            "Family finance and consumer education"]),
        ("Clothing and Textiles", [
            "Textile fibres, yarns and fabric manufacture", "Clothing construction",
            "Dyeing, printing, finishing and traditional textiles"]),
        ("Home Science Extension and Communication", [
            "Communication and extension methods; audio-visual aids", "Programme planning, entrepreneurship and women's empowerment"]),
    ]),
    # ---- OICL Administrative Officer (Agriculture Specialist): the advertisement gives no topics; this list is ours ----
    ("OICL_AGRI", "Agriculture and Agricultural Engineering (OICL)", [
        ("Farm Machinery and Power", ["Tractors and IC engines", "Tillage, sowing and planting machines", "Harvesting and threshing machines", "Farm power and energy"]),
        ("Irrigation, Pumps and Drainage", ["Water requirement of crops and consumptive use", "Irrigation methods", "Pumps and pumping systems", "Drainage"]),
        ("Soil and Water Conservation Engineering", ["Soil erosion and its control", "Watershed management", "Land surveying and levelling"]),
        ("Agricultural Structures", ["Farmstead and farm buildings", "Building materials", "Environmental control in farm buildings"]),
        ("Agronomy", ["Crop classification and cropping systems", "Tillage, seed rate and sowing", "Weed management", "Dryland and rainfed farming", "Major field crops", "Organic and conservation agriculture", "Weather and crops"]),
        ("Soil Science", ["Soil formation and classification", "Physical and chemical properties of soil", "Soil fertility, fertilizers and manures", "Soil testing", "Saline, sodic and acid soils"]),
        ("Horticulture", ["Fruit crops", "Vegetable crops", "Flowers and landscaping", "Plantation, spice and medicinal crops", "Propagation and nursery", "Post-harvest management"]),
        ("Plant Pathology", ["Fungal, bacterial and viral diseases", "Disease cycle and spread", "Nematodes", "Disease management and fungicides"]),
        ("Entomology", ["Insect body and classification", "Pests of major crops", "Integrated pest management", "Pesticides and their use"]),
        ("Genetics, Plant Breeding and Seeds", ["Mendelian genetics and chromosomes", "Breeding methods, hybrids and heterosis", "Seed production, testing and certification"]),
        ("Agricultural Economics and Extension", ["Farm management and cost concepts", "Marketing, MSP and price policy", "Credit, crop insurance and schemes", "Cooperatives and FPOs", "Extension methods and rural development"]),
        ("Statistics and Biotechnology", ["Averages, variance, correlation and regression", "Probability and experimental designs", "DNA, RNA and genes", "Tissue culture and genetic engineering"]),
    ]),
    # ---- UPSSSC Junior Engineer (Agriculture): syllabus of advertisement 19-Exam/2026 ----
    ("UPJE_AE", "Agricultural Engineering", [
        ("Farm Power and Non-Conventional Energy Sources", ["Human and animal power", "Mechanical, electrical and wind power", "Sources of energy"]),
        ("I.C. Engine", ["Engine parts and working", "Two-stroke and four-stroke engines", "Fuel, cooling, lubrication and ignition systems"]),
        ("Tractor", ["Types of tractors", "Clutch, gearbox, differential and brakes", "Hydraulic system, PTO and hitch", "Cost of use"]),
        ("Biogas Technology", ["Biogas production", "Types of biogas plants", "Uses of biogas and slurry"]),
        ("Wind and Solar Energy Technology", ["Wind energy and windmills", "Solar collectors, cookers and dryers", "Photovoltaic systems"]),
        ("Post-Harvest Technology and Agro-Waste Industries", ["Cleaning and grading", "Milling", "Storage and handling"]),
        ("Agro-Based Industries", ["Sugarcane, khandsari and jaggery", "Use of vegetable and animal waste", "Soybean and potato by-products", "Dehydration of vegetables"]),
        ("Farm Machinery and Land Development Machinery", ["Tillage machinery", "Sowing, harvesting and threshing machinery", "Dozer, scraper, drag hoe and dragline"]),
        ("Irrigation and Drainage Engineering", ["Waterlogging and salinity", "Surface drainage", "Subsurface drainage"]),
        ("Water Requirement of Plants", ["Soil and water relationship", "Evapotranspiration", "Irrigation scheduling"]),
        ("Irrigation Methods and Minor Irrigation", ["Surface, sprinkler and drip irrigation", "Irrigation efficiencies", "Land levelling", "Wells, tube wells and pumps"]),
        ("Soil and Water Conservation Engineering", ["Soil erosion", "Agronomic measures", "Bunds and terraces", "Gully control, check dams and spillways"]),
        ("Land Reclamation and Ravine Reclamation", ["Usar (salt-affected) soils and salt-tolerant crops", "Wasteland and sandy soils", "Sand dunes", "Ravine reclamation"]),
    ]),
    ("UPJE_IT", "Computer and Information Technology", [
        ("Computer Basics and Office Software", ["History of computers and information technology", "Hardware and software", "Input and output devices", "Operating system", "MS Word and MS Excel", "Printer, tablet and mobile"]),
        ("Internet, Digital Services and New Technology", ["Internet, World Wide Web and IP address", "E-mail and social networking", "E-governance and digital payments", "Future skills and cyber security", "Artificial intelligence, big data, machine learning and Internet of Things", "India's achievements in technology"]),
    ]),
    ("UPJE_UP", "General Information about Uttar Pradesh", [
        ("History, Culture and Literature", ["History, culture, art and architecture", "Festivals, folk dance and social customs", "Literature and regional languages", "Heritage and tourism"]),
        ("Geography, Environment and Natural Resources", ["Climate, soil, forest and wildlife", "Mines and minerals"]),
        ("Economy, Agriculture and Industry", ["Agriculture", "Industry and business", "Employment"]),
        ("Polity and Administration", []),
        ("Current Events and Achievements", []),
    ]),
]

GATE_CORE = ["GA", "ENGG_MATH", "FARM_MACHINERY", "FARM_POWER", "SWCE", "IDE", "APE", "DFE"]
TECHNICAL = ["ENGG_MATH", "FARM_MACHINERY", "FARM_POWER", "SWCE", "IDE", "APE", "DFE", "RE", "SOM"]


# Groups shown on the examinations page, in this order.
EXAM_CATEGORIES = [
    {"code": "GENERAL", "name": "General examinations",
     "description": "National examinations: GATE, ICAR, CWC and UPSC."},
    {"code": "STATE_AE", "name": "State AE examinations",
     "description": "Agricultural Engineering recruitment by state public service commissions."},
]

# ICAR T-3/T-4 Mains (Paper II) functional groups related to agriculture (letters as in the official syllabus;
# Civil, Electrical, Electronics, Library and IT groups are not offered on this site):
# (subject code, group letter, group name). The Mains paper is the same format for every group.
TA_GROUPS = [
    ("TA_AGRI_MAINS", "A", "Field/Farm and Laboratory Technician (Agriculture)"),
    ("TA_ANSCI_MAINS", "B", "Field/Farm and Laboratory Technician (Animal Science)"),
    ("TA_FISH_MAINS", "C", "Field/Farm and Laboratory Technician (Fisheries Science)"),
    ("TA_HOMESCI_MAINS", "D", "Field/Farm and Laboratory Technician (Home Science / Community Science)"),
    ("TA_AE_MAINS", "F", "Workshop Staff (Agricultural Engineering)"),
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
                # numerical_percent: share of questions needing a calculation, measured on the GATE AG
                # 2012-2022 papers (about 34% in General Aptitude, 78% in the technical section).
                {"name": "General Aptitude", "questions": 10, "marks": 15, "subject_codes": ["GA"],
                 "numerical_percent": 30},
                {"name": "Agricultural Engineering", "questions": 55, "marks": 85,
                 "subject_codes": [c for c in GATE_CORE if c != "GA"], "numerical_percent": 80},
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
            ], "question_types": ["MCQ"], "mark_values": [4],
                # Share of questions needing a calculation: 111 of 600 (18.5%) in the 2020-2024 papers.
                "numerical_percent": 18},
            "source_note": "Check the current ICAR/NTA information bulletin: admission routes have changed in recent years.",
        }],
    },
    {
        "code": "CWC_MT_TECH",
        "category": "GENERAL",
        "name": "CWC Assistant Manager (Technical)",
        "short_name": "CWC AM (Technical)",
        "conducting_body": "Central Warehousing Corporation",
        "description": "Central Warehousing Corporation online test for Assistant Manager (Technical), Post Code 02 "
                       "(earlier Management Trainee (Technical)).",
        "subjects": ["CWC_PROF", "GEN_AWARENESS", "ENGLISH", "REASONING_COMPUTER", "DATA_QUANT"],
        # Share of the 200 objective marks.
        "weightage": {"CWC_PROF": 30, "GEN_AWARENESS": 20, "ENGLISH": 20, "REASONING_COMPUTER": 15,
                      "DATA_QUANT": 15},
        "patterns": [{
            "name": "CWC Assistant Manager (Technical) online test",
            "effective_from_year": 2026,
            "duration_minutes": 150,
            "total_questions": 200,
            "total_marks": 200,
            "marking_scheme": "QUARTER_NEGATIVE",
            "blueprint": {
                "separately_timed": True,
                "sections": [
                    {"name": "Professional/Subject Knowledge", "questions": 60, "marks": 60, "duration_minutes": 55,
                     "subject_codes": ["CWC_PROF"]},
                    {"name": "General Awareness", "questions": 40, "marks": 40, "duration_minutes": 20,
                     "subject_codes": ["GEN_AWARENESS"]},
                    {"name": "English Language", "questions": 40, "marks": 40, "duration_minutes": 25,
                     "subject_codes": ["ENGLISH"]},
                    {"name": "Reasoning and Computer Aptitude", "questions": 30, "marks": 30,
                     "duration_minutes": 25, "subject_codes": ["REASONING_COMPUTER"]},
                    {"name": "Data Analysis & Interpretation and Quantitative Aptitude", "questions": 30,
                     "marks": 30, "duration_minutes": 25, "subject_codes": ["DATA_QUANT"]},
                ],
                "question_types": ["MCQ"],
                "mark_values": [1],
            },
            "is_verified": False,
            "source_note": "Pattern and syllabus for Assistant Manager (Technical), Post Code 02, as sent by the owner "
                           "(202 questions, 230 marks, 3 hours). Online tests here cover the five objective tests "
                           "(200 questions, 150 min); the 30-mark descriptive English test (2 questions, 30 min) is "
                           "not part of them. Negative marking (1/4) is carried over from the 2024 advertisement: "
                           "check the new advertisement.",
        }],
        "syllabus_documents": [{
            "year": 2024,
            "title": "CWC recruitment advertisement 2024/01 (Management Trainee (Technical) syllabus on page 12)",
            "url": "/syllabus/CWC_2024_Advertisement.pdf",
            "source_note": "Official advertisement, Central Warehousing Corporation, 14.12.2024.",
        }],
    },
    {
        "code": "ICAR_T3_T4",
        "category": "GENERAL",
        "name": "ICAR Technical Assistant (T-3) / Senior Technical Assistant (T-4)",
        "short_name": "ICAR T-3/T-4",
        "conducting_body": "Agricultural Scientists Recruitment Board (ASRB) for ICAR",
        "description": "ASRB Centralized Combined Examination for Technical Assistant (T-3) in ICAR institutes and "
                       "Senior Technical Assistant (T-4) in KVKs. Prelims (Paper I) is common to all functional "
                       "groups and qualifying; Mains (Paper II) is set for the functional group you apply for, "
                       "and selection is on Mains only, with no interview.",
        "subjects": [code for code, _, _ in TA_GROUPS],
        "general_subjects": ["GEN_AWARENESS", "ENGLISH", "DATA_QUANT", "TA_GEN_AGRI"],
        "weightage": {},
        "patterns": [
            {
                "name": "Prelims (Paper I)",
                "effective_from_year": 2026,
                "duration_minutes": 60,
                "total_questions": 100,
                "total_marks": 100,
                "marking_scheme": "QUARTER_NEGATIVE",
                "blueprint": {
                    "qualifying": True,
                    "sections": [
                        {"name": "General Knowledge", "questions": 25, "marks": 25,
                         "subject_codes": ["GEN_AWARENESS"]},
                        {"name": "General English", "questions": 25, "marks": 25, "subject_codes": ["ENGLISH"]},
                        {"name": "Quantitative Aptitude", "questions": 25, "marks": 25,
                         "subject_codes": ["DATA_QUANT"]},
                        {"name": "General Agriculture", "questions": 25, "marks": 25,
                         "subject_codes": ["TA_GEN_AGRI"]},
                    ],
                    "question_types": ["MCQ"],
                    "mark_values": [1],
                },
                "source_note": "ASRB notification F. No. 2(2)/2025-Exam dated 11.11.2026, Annexure VI: 100 questions "
                               "of 1 mark in 1 hour, 0.25 mark deducted per wrong answer, qualifying (UR 30%, "
                               "EWS/OBC 25%, SC/ST/PwBD 20%); common to all functional groups; 1:15 shortlisting "
                               "for Mains.",
            },
        ] + [
            {
                "name": f"Mains (Paper II) - {group}",
                "effective_from_year": 2026,
                "duration_minutes": 120,
                "total_questions": 100,
                "total_marks": 300,
                "marking_scheme": "THIRD_NEGATIVE",
                "blueprint": {
                    "sections": [{"name": group, "questions": 100, "marks": 300, "subject_codes": [code]}],
                    "question_types": ["MCQ"],
                    "mark_values": [3],
                    **({"numerical_percent": 15} if code == "TA_AE_MAINS" else {}),
                },
                "source_note": "ASRB notification F. No. 2(2)/2025-Exam dated 11.11.2026, Annexure VI: 100 questions "
                               "of 3 marks (300 marks) in 2 hours, 1 mark deducted per wrong answer. Syllabus: "
                               f"functional group ({letter}) of the ICAR OM dated 28.09.2026."
                               + (" The share of numerical questions is our estimate." if code == "TA_AE_MAINS" else ""),
            }
            for code, letter, group in TA_GROUPS
        ],
        "syllabus_documents": [
            {
                "year": 2026,
                "title": "ICAR T-3/T-4 syllabus for Prelims and Mains (all functional groups)",
                "url": "/syllabus/ICAR_T3_T4_Syllabus_2026.pdf",
                "source_note": "Official syllabus, ICAR OM TS-19(6)/2024-Estt.IV dated 28.09.2026 (asrb.gov.in).",
            },
            {
                "year": 2026,
                "title": "ASRB notification: Centralized Combined Examination 2026 for T-3 and T-4",
                "url": "/syllabus/ASRB_T3_T4_Notification_2026.pdf",
                "source_note": "Official notification F. No. 2(2)/2025-Exam dated 11.11.2026.",
            },
        ],
    },
    {
        "code": "NSC_DT_AE",
        "category": "GENERAL",
        "name": "National Seeds Corporation - Diploma Trainee (Agricultural Engineering)",
        "short_name": "NSC Diploma Trainee",
        "conducting_body": "National Seeds Corporation Limited",
        "description": "Computer based test for Diploma Trainee (Agri. Engg.), advertisement RECTT/2/NSC/2026, on "
                       "21 February 2027 (tentative). 100 questions, 1 mark each, 90 minutes, one-fourth of a mark cut "
                       "for a wrong answer; 35 marks are needed to qualify.",
        "subjects": ["FARM_MACHINERY", "FARM_POWER", "SWCE", "IDE", "APE"],
        "general_subjects": ["REASONING_COMPUTER", "GEN_AWARENESS", "ENGLISH", "DATA_QUANT"],
        "weightage": {},
        "patterns": [{
            "name": "Computer Based Test",
            "effective_from_year": 2026,
            "duration_minutes": 90,
            "total_questions": 100,
            "total_marks": 100,
            "marking_scheme": "QUARTER_NEGATIVE",
            "blueprint": {
                "sections": [
                    {"name": "Professional Knowledge", "questions": 70, "marks": 70, "duration_minutes": 60,
                     "subject_codes": ["FARM_MACHINERY", "FARM_POWER", "SWCE", "IDE", "APE"]},
                    {"name": "Aptitude Test (6 parts of 5 questions)", "questions": 30, "marks": 30, "duration_minutes": 30,
                     "subject_codes": ["REASONING_COMPUTER", "GEN_AWARENESS", "ENGLISH", "DATA_QUANT"]},
                ],
                "question_types": ["MCQ"],
                "mark_values": [1],
            },
            "is_verified": False,
            "source_note": "Pattern and the five technical areas from the Corporation's advertisement RECTT/2/NSC/2026 "
                           "(read from a copy on another website). The topics inside each area are our own list.",
        }],
    },
    {
        "code": "OICL_AO_AG",
        "category": "GENERAL",
        "name": "OICL Administrative Officer - Agriculture Specialist",
        "short_name": "OICL AO Agriculture",
        "conducting_body": "The Oriental Insurance Company Limited",
        "description": "Administrative Officer (Scale I), Agriculture Specialist, advertisement OICL/RECRT/DR-AO 2026. "
                       "Prelims: 100 questions in 60 minutes. Mains: 200 objective questions in 150 minutes, 40 of them on "
                       "agriculture, then a 30-minute English writing test that is only for passing. One-fourth of the mark "
                       "is cut for a wrong answer.",
        "subjects": ["OICL_AGRI"],
        "general_subjects": ["REASONING_COMPUTER", "ENGLISH", "DATA_QUANT", "GEN_AWARENESS"],
        "weightage": {},
        "patterns": [
            {
                "name": "Prelims",
                "effective_from_year": 2026,
                "duration_minutes": 60,
                "total_questions": 100,
                "total_marks": 100,
                "marking_scheme": "QUARTER_NEGATIVE",
                "blueprint": {
                    "qualifying": True,
                    "separately_timed": True,
                    "sections": [
                        {"name": "English Language", "questions": 30, "marks": 30, "duration_minutes": 20,
                         "subject_codes": ["ENGLISH"]},
                        {"name": "Reasoning Ability", "questions": 35, "marks": 35, "duration_minutes": 20,
                         "subject_codes": ["REASONING_COMPUTER"]},
                        {"name": "Quantitative Aptitude", "questions": 35, "marks": 35, "duration_minutes": 20,
                         "subject_codes": ["DATA_QUANT"]},
                    ],
                    "question_types": ["MCQ"],
                    "mark_values": [1],
                },
                "is_verified": False,
                "source_note": "Advertisement OICL/RECRT/DR-AO 2026 dated 29.12.2026, page 9.",
            },
            {
                "name": "Mains",
                "effective_from_year": 2026,
                "duration_minutes": 150,
                "total_questions": 200,
                "total_marks": 200,
                "marking_scheme": "QUARTER_NEGATIVE",
                "blueprint": {
                    "separately_timed": True,
                    "sections": [
                        {"name": "Reasoning", "questions": 40, "marks": 40, "duration_minutes": 30,
                         "subject_codes": ["REASONING_COMPUTER"]},
                        {"name": "English Language", "questions": 40, "marks": 40, "duration_minutes": 30,
                         "subject_codes": ["ENGLISH"]},
                        {"name": "General Awareness", "questions": 40, "marks": 40, "duration_minutes": 25,
                         "subject_codes": ["GEN_AWARENESS"]},
                        {"name": "Quantitative Aptitude", "questions": 40, "marks": 40, "duration_minutes": 30,
                         "subject_codes": ["DATA_QUANT"]},
                        {"name": "Professional Knowledge (Agriculture)", "questions": 40, "marks": 40,
                         "duration_minutes": 35, "subject_codes": ["OICL_AGRI"]},
                    ],
                    "question_types": ["MCQ"],
                    "mark_values": [1],
                },
                "is_verified": False,
                "source_note": "Advertisement OICL/RECRT/DR-AO 2026 dated 29.12.2026, page 11. It gives no topics for the "
                               "Agriculture part: the topic list is our own. The English writing test (essay, precis and "
                               "comprehension, 30 marks) is not part of our tests.",
            },
        ],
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
    {
        # Only a label for previous-year questions: General Studies questions of the BPSC Combined Competitive
        # (civil services) Prelims are reused, with our own answers and explanations, in the GS sections of
        # the engineering exams. No tests are made for this exam itself.
        "code": "BPSC_CCE",
        "category": "GENERAL",
        "name": "BPSC Combined Competitive Examination (Prelims) - General Studies",
        "short_name": "BPSC CCE",
        "conducting_body": "Bihar Public Service Commission",
        "description": "Source of previous-year General Studies questions used in the GS sections of the "
                       "engineering exams.",
        "is_active": False,
        "subjects": ["GEN_AWARENESS", "BR_GK"],
        "weightage": {},
        "patterns": [],
    },
    # ---- State AE examinations: add a new state by copying one of these ----
    {
        "code": "BPSC_AE",
        "category": "STATE_AE",
        "name": "Bihar PSC (BPSC) - Bihar Agriculture Service, Category 2 (Agricultural Engineering)",
        "short_name": "BPSC AE",
        "conducting_body": "Bihar Public Service Commission",
        "description": "Bihar Agriculture Service Category-2 (Agri. Engg.): two Agricultural Engineering papers, "
                       "plus General Hindi and General Knowledge.",
        "subjects": ["BR_AE_P1", "BR_AE_P2"],
        "general_subjects": ["BR_HINDI", "BR_GK"],
        "weightage": {},
        "patterns": [{
            "name": f"Agricultural Engineering Paper {n}",
            "effective_from_year": 2023,
            "duration_minutes": 120,
            "total_questions": 100,
            "total_marks": 200,
            "marking_scheme": "NO_NEGATIVE",
            "blueprint": {"sections": [
                {"name": f"Agricultural Engineering Paper {n}", "questions": 100, "marks": 200,
                 "subject_codes": [f"BR_AE_P{n}"]},
            ], "question_types": ["MCQ"], "mark_values": [2],
                # Share of questions needing a calculation: about 6% in the 2023 papers.
                "numerical_percent": 5},
            "is_verified": False,
            "source_note": "From the 2023 question booklets: 100 objective questions of 2 marks each in 2 hours. "
                           "The booklets state no negative marking; check the advertisement for the current year.",
        } for n in (1, 2)],
        "syllabus_documents": [
            {
                "year": 2024,
                "title": "BPSC Bihar Agriculture Service Category-2 (Agri. Engg.) syllabus, Papers 1 and 2",
                "url": "/syllabus/BPSC_Agri_Engg_Syllabus_2024.pdf",
                "source_note": "Official syllabus (scanned, signed 2024).",
            },
            {
                "year": 2024,
                "title": "BPSC General Hindi and General Knowledge syllabus (in Hindi)",
                "url": "/syllabus/BPSC_General_Hindi_GK_Syllabus_2024.pdf",
                "source_note": "Official syllabus (2024).",
            },
        ],
    },
    {
        "code": "RPSC_AE",
        "category": "STATE_AE",
        "name": "Rajasthan PSC (RPSC) - Assistant Agriculture Engineer",
        "short_name": "RPSC AAE",
        "conducting_body": "Rajasthan Public Service Commission, Ajmer",
        "description": "Competitive examination for the post of Assistant Agriculture Engineer, Agriculture "
                       "Department, Rajasthan. One objective paper in English. The official syllabus covers "
                       "Agriculture Engineering only: General Hindi and General Studies are included for general "
                       "preparation, based on the UPPSC syllabus, as RPSC has published none for this post.",
        "subjects": ["RJ_SURVEY", "RJ_SWC", "RJ_IDE", "RJ_FPM", "RJ_PROC", "RJ_ELEC_HOUSING", "RJ_RE"],
        "general_subjects": ["GEN_HINDI", "RJ_GS"],
        "weightage": {},
        "patterns": [{
            "name": "Assistant Agriculture Engineer competitive examination",
            "effective_from_year": 2026,
            "duration_minutes": 150,
            "total_questions": 150,
            "total_marks": 150,
            "marking_scheme": "THIRD_NEGATIVE",
            "blueprint": {
                "contents": ["Agriculture Engineering (7 units)"],
                "subject_codes": ["RJ_SURVEY", "RJ_SWC", "RJ_IDE", "RJ_FPM", "RJ_PROC", "RJ_ELEC_HOUSING", "RJ_RE"],
                "question_types": ["MCQ"],
                "mark_values": [1],
                "medium": "English",
                # Measured: 4 of the 150 questions in the 2026 paper need a calculation.
                "numerical_percent": 3,
            },
            "is_verified": False,
            "source_note": "Questions, marks, time and medium from the official RPSC syllabus PDF, which says only "
                           "'There will be Negative Marking': 1/3 is assumed (RPSC's usual rule) until checked "
                           "against the advertisement. The PDF is undated; 2026 is the year it was added. "
                           "The 2026 question paper's instructions agree: 150 questions, 2 h 30 min, "
                           "one-third of a question's marks deducted for a wrong answer.",
        }],
        "syllabus_documents": [{
            "year": 2026,
            "title": "RPSC Assistant Agriculture Engineer syllabus and pattern",
            "url": "/syllabus/RPSC_Assistant_Agriculture_Engineer_Syllabus.pdf",
            "source_note": "Official syllabus, Rajasthan Public Service Commission, Ajmer (undated).",
        }],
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
        "subjects": ["ENGG_APTITUDE"],
        "general_subjects": ["GEN_HINDI", "UP_GK", "UP_GS"],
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
    {
        "code": "UPSSSC_JE_AG",
        "category": "STATE_AE",
        "name": "UPSSSC Junior Engineer (Agriculture), Uttar Pradesh",
        "short_name": "UPSSSC JE",
        "conducting_body": "Uttar Pradesh Subordinate Services Selection Commission",
        "description": "Main exam for Junior Engineer (Agriculture) posts under the Directorate of Agriculture, "
                       "advertisement 19-Exam/2026, for candidates shortlisted from PET 2025: 10 January 2027, "
                       "10 am to 12 noon. The admit card can be downloaded only after paying the main exam fee. "
                       "100 questions, 1 mark each, 2 hours, one-fourth of a mark cut for a wrong answer: Agricultural "
                       "Engineering 65, Computer 15, Uttar Pradesh 20. The tests here cover the first two parts "
                       "(80 questions). There are no Uttar Pradesh questions yet: prepare that part separately. The "
                       "split of questions is from published summaries of the advertisement; the Commission's notices "
                       "confirm the date, time and length.",
        "subjects": ["UPJE_AE", "UPJE_IT"],
        "general_subjects": ["UPJE_UP"],
        "weightage": {"UPJE_AE": 65, "UPJE_IT": 15, "UPJE_UP": 20},
        "patterns": [{
            "name": "Written Examination",
            "effective_from_year": 2026,
            "duration_minutes": 120,
            "total_questions": 100,
            "total_marks": 100,
            "marking_scheme": "QUARTER_NEGATIVE",
            "blueprint": {
                "sections": [
                    {"name": "Agricultural Engineering", "questions": 65, "marks": 65, "subject_codes": ["UPJE_AE"]},
                    {"name": "Computer and Information Technology", "questions": 15, "marks": 15,
                     "subject_codes": ["UPJE_IT"]},
                    {"name": "General Information about Uttar Pradesh", "questions": 20, "marks": 20,
                     "subject_codes": ["UPJE_UP"]},
                ],
                "question_types": ["MCQ"],
                "mark_values": [1],
            },
            "is_verified": False,
            "source_note": "Date, time (10:00 to 12:00) and PET-2025 shortlist from the Commission's notices of "
                           "24 December 2026 and 1 January 2027. Question split, marking and syllabus from published "
                           "summaries of the advertisement: the advertisement itself is no longer listed on the "
                           "Commission's website, so these are not checked.",
        }],
    },
    {
        "code": "MPESB_G3_AE",
        "category": "STATE_AE",
        "name": "MPESB Group-3 Sub Engineer - Agricultural Engineering (Paper J)",
        "short_name": "MPESB Sub Engineer",
        "conducting_body": "Madhya Pradesh Employees Selection Board",
        "description": "Group-3 combined recruitment test 2026 (second), Paper J: Agricultural Engineering. 200 "
                       "questions, 1 mark each, 3 hours, 0.25 mark cut for a wrong answer: 100 marks general and 100 "
                       "marks Agricultural Engineering.",
        "subjects": ["FARM_MACHINERY", "FARM_POWER", "SWCE", "IDE", "APE", "RE"],
        "general_subjects": ["GEN_AWARENESS", "GEN_HINDI", "ENGLISH", "DATA_QUANT", "REASONING_COMPUTER"],
        "weightage": {},
        "patterns": [{
            "name": "Online Examination",
            "effective_from_year": 2026,
            "duration_minutes": 180,
            "total_questions": 200,
            "total_marks": 200,
            "marking_scheme": "QUARTER_NEGATIVE",
            "blueprint": {
                "sections": [
                    {"name": "Section A: GK, Hindi, English, Mathematics, Reasoning, Science and Computer",
                     "questions": 100, "marks": 100,
                     "subject_codes": ["GEN_AWARENESS", "GEN_HINDI", "ENGLISH", "DATA_QUANT", "REASONING_COMPUTER"]},
                    {"name": "Section B: Agricultural Engineering", "questions": 100, "marks": 100,
                     "subject_codes": ["FARM_MACHINERY", "FARM_POWER", "SWCE", "IDE", "APE", "RE"]},
                ],
                "question_types": ["MCQ"],
                "mark_values": [1],
            },
            "is_verified": False,
            "source_note": "Pattern and marking from the Board's rulebook (rule 3.8 and chapter 4). The rulebook gives no "
                           "topics for Agricultural Engineering and no marks for each general subject: the topics and the "
                           "even split of Section A in our tests are our own.",
        }],
    },
]

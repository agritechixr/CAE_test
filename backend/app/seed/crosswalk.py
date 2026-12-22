"""Syllabus crosswalk: which reference-syllabus topics each state exam topic covers.

The reference syllabus is the set of subjects shared by GATE AG and ICAR PG (REFERENCE_SUBJECTS).
Every other exam's technical topic lists the reference topics or subtopics it covers, written as
"SUBJECT/Topic" (the topic and all its subtopics) or "SUBJECT/Topic/Subtopic" (that subtopic only).

Test generation uses these links to pick questions from the whole bank (previous-year papers of
any exam, new questions) for a test, matched by syllabus. A question may go into a test topic when
everything its own topic covers lies inside what the test topic covers. So a GATE question on
"Wells and Pumps/Pump characteristics" can go into BPSC "Hydraulic Machines and Soil Mechanics",
but a BPSC "Workshop Technology" question (no links) never goes into a GATE test.

Topics with no reference counterpart (e.g. Rajasthan programmes, factory acts, welding) are simply
left out: their questions stay with their own exam. Edit this file and run the seed to change links.
"""

# GEN_AWARENESS (the CWC MT General Awareness subject) is the reference for the state exams' general
# knowledge papers, so their tests can use the general awareness question bank. GA/Analytical Aptitude
# (reasoning) is the reference for the CWC and state reasoning topics, GA/Verbal Aptitude for CWC's English, and
# GA/Quantitative Aptitude for CWC's quantitative aptitude and the state papers' elementary mathematics.
# BR_HINDI (the BPSC General Hindi paper) is the reference for the UPPSC/RPSC General Hindi topics it shares
# (idioms, one-word substitution, spelling, word meaning), so those tests can use the BPSC Hindi questions.
# FOOD_SCI, ENTOMOLOGY, BIOTECH and BASIC_AGRI are reference subjects for the CWC Assistant Manager (Technical)
# professional paper, so its tests can also use the food science, storage pest, biotech and grain protection questions.
# AGRI_SCI and PLANT_SCI are reference subjects for the ICAR T-3/T-4 General Agriculture section.
REFERENCE_SUBJECTS = ["GA", "ENGG_MATH", "FARM_MACHINERY", "FARM_POWER", "SWCE", "IDE", "APE", "DFE", "RE", "SOM",
                      "GEN_AWARENESS", "FOOD_SCI", "ENTOMOLOGY", "BIOTECH", "BASIC_AGRI", "BR_HINDI", "AGRI_SCI",
                      "PLANT_SCI"]

PUMPS = ["IDE/Wells and Pumps/Classification of pumps", "IDE/Wells and Pumps/Pump characteristics",
         "IDE/Wells and Pumps/Pump selection and installation"]
WELLS = ["IDE/Wells and Pumps/Types of wells", "IDE/Wells and Pumps/Steady flow through wells",
         "IDE/Wells and Pumps/Design and construction of water wells"]
WEIRS = ["SWCE/Fluid Mechanics/Flow through orifices, weirs and notches"]
SOLAR_WIND_BIOMASS = "FARM_POWER/Sources of Power/Wind, solar and biomass"
GK_HIST = ["GEN_AWARENESS/History", "GEN_AWARENESS/Art, Culture and Festivals"]
GK_EVENTS = ["GEN_AWARENESS/Economy and Government Schemes", "GEN_AWARENESS/Sports",
             "GEN_AWARENESS/Awards, Books and Personalities"]
GK_POLITY = ["GEN_AWARENESS/Indian Polity"]
GK_GEO = ["GEN_AWARENESS/Geography"]
GK_SCI = ["GEN_AWARENESS/General Science"]
STATE_GS = {  # general_studies() topics shared by the UPPSC and RPSC General Studies papers
    "Indian Polity, Economy & Culture": [*GK_POLITY, "GEN_AWARENESS/Economy and Government Schemes",
                                         "GEN_AWARENESS/Art, Culture and Festivals"],
    "Current National and International Important Events": GK_EVENTS,
    "Indian Agriculture, Commerce & Trade": ["GEN_AWARENESS/Economy and Government Schemes"],
    "General Science": GK_SCI,
    "History of India": GK_HIST,
    "World Geography & Indian Geography": GK_GEO,
    "Indian National Movement": ["GEN_AWARENESS/History"],
    "Logical Reasoning": ["GA/Analytical Aptitude"],
    "Elementary Mathematics (Arithmetic, Algebra and Geometry)": ["GA/Quantitative Aptitude"],
}

CROSSWALK: dict[str, dict[str, list[str]]] = {
    # ---- General Hindi (UPPSC, RPSC) -> the BPSC General Hindi question types ----
    "GEN_HINDI": {
        "मुहावरे और लोकोक्तियाँ": ["BR_HINDI/मुहावरे"],
        "अनेक शब्दों के लिए एक शब्द": ["BR_HINDI/वाक्यांश के लिए एक शब्द"],
        "वर्ण, वर्तनी और उच्चारण": ["BR_HINDI/शुद्ध वर्तनी"],
        "पर्यायवाची शब्द, विलोम शब्द, शब्द युग्म, लिंग परिवर्तन, वचन परिवर्तन आदि": ["BR_HINDI/शब्दार्थ (रेखांकित शब्द का अर्थ)"],
    },
    # ---- General knowledge papers of the state exams -> General Awareness ----
    "BR_GK": {
        "Current events (सामयिक घटनाएँ)": [*GK_EVENTS, *GK_POLITY, *GK_SCI],
        "Indian history and culture": GK_HIST,
        "Geography": GK_GEO,
    },
    "UP_GK": {
        "Current Affairs": GK_EVENTS, "Indian History": GK_HIST, "Indian Geography": GK_GEO,
        "Indian Polity": GK_POLITY, "General Science / Science in Everyday Life": GK_SCI,
        "Important Events": GK_EVENTS,
    },
    "UP_GS": STATE_GS,
    "REASONING_COMPUTER": {"Reasoning": ["GA/Analytical Aptitude"]},
    "ENGLISH": {"Verbal Ability": ["GA/Verbal Aptitude"]},
    "DATA_QUANT": {"Quantitative Aptitude": ["GA/Quantitative Aptitude"],
                   "Data Analysis and Interpretation": ["GA/Quantitative Aptitude/Data interpretation"]},
    # ---- CWC Assistant Manager (Technical): Professional/Subject Knowledge ----
    "CWC_PROF": {
        "Agricultural Process Engineering & Storage Systems/Engineering properties of agricultural produce": [
            "APE/Engineering Properties of Agricultural Produce"],
        "Agricultural Process Engineering & Storage Systems/Drying and moisture management": [
            "APE/Evaporation and Drying/Drying kinetics", "APE/Evaporation and Drying/Hydrothermal treatments",
            "APE/Evaporation and Drying/Tray, drum and spray dryers",
            "APE/Evaporation and Drying/Psychrometry - properties of air-water vapour mixture"],
        "Agricultural Process Engineering & Storage Systems/Cleaning, grading and material handling": [
            "APE/Size Reduction and Material Handling/Cleaning and grading",
            "APE/Size Reduction and Material Handling/Effectiveness of separation",
            "APE/Size Reduction and Material Handling/Size separation by screening",
            "APE/Size Reduction and Material Handling/Pneumatic, bucket, screw and belt conveying"],
        "Agricultural Process Engineering & Storage Systems/Processing of cereals, pulses and oilseeds": [
            "APE/Evaporation and Drying/Drying and milling of cereals, pulses and oilseeds"],
        "Agricultural Process Engineering & Storage Systems/"
        "Storage systems: godowns, silos, controlled and modified atmosphere storage": [
            "APE/Storage Systems/Controlled and modified atmosphere storage",
            "APE/Storage Systems/Godowns, bins and grain silos"],
        "Agricultural Process Engineering & Storage Systems/Packaging": [
            "APE/Storage Systems/Packaging materials and machines"],
        "Food Engineering & Preservation/Heat and mass transfer (basic concepts)": ["DFE/Heat and Mass Transfer"],
        "Food Engineering & Preservation/Food preservation by cooling, freezing, refrigeration and cold storage": [
            "DFE/Preservation of Food/Preservation of food by cooling and freezing",
            "DFE/Preservation of Food/Refrigeration and cold storage basics and applications"],
        "Food Engineering & Preservation/Pasteurization and sterilization": [
            "DFE/Preservation of Food/Pasteurization and sterilization of milk and other liquid foods",
            "DFE/Preservation of Food/Kinetics of microbial death"],
        "Food Engineering & Preservation/Water activity and food storage principles": [
            "DFE/Heat and Mass Transfer/Water activity, sorption and desorption isotherms"],
        "Food Chemistry & Nutrition": ["FOOD_SCI/Food Chemistry and Nutrition"],
        "Food Microbiology & Pest Control": ["FOOD_SCI/Food Microbiology", "ENTOMOLOGY/Storage Entomology",
                                             "ENTOMOLOGY/Vertebrate Pests", "BASIC_AGRI/Grain Protection"],
        "General Biology & Biotechnology": ["BIOTECH/Microbes: Beneficial and Harmful", "BIOTECH/Genetic Engineering",
                                           "BIOTECH/Biotechnological Principles"],
        "Grain Storage, Quality Control & Chemical Preservation": ["BASIC_AGRI/Grain Protection",
                                                                   "BASIC_AGRI/Post-harvest Care"],
    },
    "RJ_GS": STATE_GS,
    "GS": {
        "Current Affairs": GK_EVENTS,
        "Indian Polity and Economy": [*GK_POLITY, "GEN_AWARENESS/Economy and Government Schemes"],
        "History and Geography": [*GK_HIST, *GK_GEO],
        "General Science": GK_SCI,
    },
    # ---- BPSC Agricultural Engineering Paper 1 ----
    "BR_AE_P1": {
        "Fluid Mechanics": ["SWCE/Fluid Mechanics"],
        "Hydraulic Machines and Soil Mechanics": ["SWCE/Soil Mechanics", *PUMPS],
        "Irrigation": ["IDE/Soil-Water-Plant Relationship", "IDE/Irrigation Water Conveyance and Application Methods",
                       *WEIRS],
        "Drainage": ["IDE/Agricultural Drainage", *PUMPS],
        "Groundwater and Wells": ["IDE/Groundwater Hydrology", *WELLS],
        "Land Development and Water Resources Planning": [
            "SWCE/Watershed Management/Land use capability classification",
            "IDE/Agricultural Drainage/Leaching requirement and salinity control"],
        "Surveying": ["SWCE/Surveying and Leveling"],
        "Strength of Materials and Engineering Materials": ["SOM/Strength of Materials"],
        "Hydrology": ["SWCE/Hydrology"],
        "Dryland Farming": ["SWCE/Hydrology/Analysis of precipitation data", "SWCE/Hydrology/Drought and its classification",
                            "SWCE/Watershed Management/Rainwater harvesting"],
        "Soil and Water Conservation": ["SWCE/Soil and Water Erosion", "SWCE/Watershed Management", *WEIRS],
    },
    # ---- BPSC Agricultural Engineering Paper 2 ----
    "BR_AE_P2": {
        "Engineering Mechanics and Thermodynamics": [
            "SOM/Engineering Mechanics", "FARM_POWER/Farm Power/Thermodynamic principles of I.C. engines"],
        "Farm Power and Renewable Energy": ["FARM_POWER/Sources of Power", "FARM_POWER/Farm Power",
                                            "FARM_POWER/Tractors and Power Tillers", "RE/Solar Energy",
                                            "RE/Biomass and Biogas", "RE/Wind Energy"],
        "Farm Machinery": ["FARM_MACHINERY/Farm Machinery"],
        "Food Processing Engineering": [
            "APE/Engineering Properties of Agricultural Produce", "APE/Size Reduction and Material Handling",
            "APE/Processing of Agricultural Produce", "APE/Evaporation and Drying/Hydrothermal treatments",
            "APE/Evaporation and Drying/Drying and milling of cereals, pulses and oilseeds"],
        "Grain Drying and Storage": [
            "APE/Evaporation and Drying", "APE/Storage Systems",
            "DFE/Preservation of Food/Refrigeration and cold storage basics and applications",
            "DFE/Heat and Mass Transfer/Water activity, sorption and desorption isotherms"],
        "Heat Transfer": [
            "DFE/Heat and Mass Transfer/Steady state heat transfer in conduction, convection and radiation",
            "DFE/Heat and Mass Transfer/Transient heat transfer in simple geometry",
            "DFE/Heat and Mass Transfer/Working principles of heat exchangers"],
        "Dairy and Food Engineering": [
            "DFE/Preservation of Food", "DFE/Heat and Mass Transfer/Working principles of heat exchangers",
            "APE/Evaporation and Drying/Concentration and drying of liquid foods",
            "APE/Storage Systems/Packaging materials and machines"],
        "Machine Design and Farm Structures": ["FARM_MACHINERY/Machine Design"],
    },
    # ---- RPSC Assistant Agriculture Engineer ----
    "RJ_SURVEY": {
        "Surveying": ["SWCE/Surveying and Leveling"],
        "Land Development": ["SWCE/Surveying and Leveling/Computation of areas and volumes",
                             "SWCE/Surveying and Leveling/Contouring", "SWCE/Soil and Water Erosion/Terraces and bunds"],
    },
    "RJ_SWC": {
        "Hydrology": ["SWCE/Hydrology/Hydrological cycle and measurement of its components",
                      "SWCE/Hydrology/Meteorological parameters and their measurement",
                      "SWCE/Hydrology/Analysis of precipitation data"],
        "Watershed": ["SWCE/Watershed Management/Watershed characterization", "SWCE/Hydrology/Runoff estimation",
                      "SWCE/Hydrology/Hydrograph analysis and unit hydrograph theory",
                      "SWCE/Watershed Management/Remote sensing and GIS applications"],
        "Erosion": ["SWCE/Soil and Water Erosion/Mechanics of wind and water erosion",
                    "SWCE/Soil and Water Erosion/Soil erosion types and factors affecting erosion",
                    "SWCE/Soil and Water Erosion/Soil loss estimation"],
        "Erosion Control": ["SWCE/Soil and Water Erosion/Biological and engineering measures to control erosion",
                            "SWCE/Soil and Water Erosion/Terraces and bunds",
                            "SWCE/Soil and Water Erosion/Vegetative waterways",
                            "SWCE/Soil and Water Erosion/Gully control structures - drop, drop inlet and chute spillways"],
        "Water Harvesting": ["SWCE/Watershed Management/Rainwater harvesting",
                             "SWCE/Watershed Management/Check dams and farm ponds"],
    },
    "RJ_IDE": {
        "Irrigation": ["IDE/Soil-Water-Plant Relationship", "IDE/Irrigation Water Conveyance and Application Methods",
                       *WEIRS],
        "Drainage": ["IDE/Agricultural Drainage"],
        "Pumps": PUMPS,
        "Water Resources Development and Management": ["IDE/Groundwater Hydrology", *WELLS],
    },
    "RJ_FPM": {
        "IC Engines": ["FARM_POWER/Farm Power"],
        "Tractors": ["FARM_POWER/Tractors and Power Tillers"],
        "Farm Machinery": ["FARM_MACHINERY/Farm Machinery"],
        "Farm Machinery Management": [
            "FARM_MACHINERY/Farm Machinery/Forces acting on a tillage tool",
            "FARM_MACHINERY/Farm Machinery/Performance parameters - field capacity, efficiency, application rate and losses",
            "FARM_MACHINERY/Farm Machinery/Cost analysis of implements and tractors",
            "FARM_POWER/Farm Power/Calculation of power, torque, fuel consumption, heat load and power losses"],
    },
    "RJ_PROC": {
        "Food Processing in Rajasthan": ["APE/Processing of Agricultural Produce/Processing of seeds and spices"],
        "Unit Operations": ["APE/Size Reduction and Material Handling",
                            "APE/Evaporation and Drying/Hydrothermal treatments",
                            "APE/Evaporation and Drying/Drying and milling of cereals, pulses and oilseeds"],
        "Heat Transfer, Drying and Evaporation": [
            "DFE/Heat and Mass Transfer", "APE/Evaporation and Drying",
            "DFE/Preservation of Food/Refrigeration and cold storage basics and applications"],
        "Storage and Preservation": ["APE/Storage Systems", "DFE/Preservation of Food"],
    },
    "RJ_RE": {
        "Solar Energy": ["RE/Solar Energy", SOLAR_WIND_BIOMASS],
        "Bio-energy": ["RE/Biomass and Biogas", "FARM_POWER/Sources of Power/Bio-fuels", SOLAR_WIND_BIOMASS],
        "Wind Energy": ["RE/Wind Energy", SOLAR_WIND_BIOMASS],
    },
    "RJ_ELEC_HOUSING": {
        "Farm Electrification": ["RE/Electrical Machines and Rural Electrification"],
        "Rural Housing": ["SOM/Strength of Materials"],
    },
    # ---- UPPSC AE Prelims: Engineering Aptitude (only the topics with a technical counterpart) ----
    "ENGG_APTITUDE": {
        "Basics of Thermodynamics": ["FARM_POWER/Farm Power/Thermodynamic principles of I.C. engines"],
        "Water Resources and Conservation Processes": [
            "SWCE/Hydrology", "SWCE/Soil and Water Erosion", "SWCE/Watershed Management"],
        "Types of Machinery Maintenance": [
            "FARM_POWER/Farm Power/Selection, operation, maintenance and repair of I.C. engines",
            "FARM_POWER/Tractors and Power Tillers/Types, selection, maintenance and repair of tractors and power tillers"],
        "Green Energy": ["RE/Solar Energy", "RE/Wind Energy", "RE/Biomass and Biogas", SOLAR_WIND_BIOMASS,
                         "FARM_POWER/Sources of Power/Bio-fuels"],
        "Handling & Storage of Products": ["APE/Storage Systems",
                                           "APE/Size Reduction and Material Handling/Pneumatic, bucket, screw and belt conveying"],
        "Disaster Management": ["SWCE/Hydrology/Drought and its classification"],
    },
    # ---- ICAR T-3/T-4 Prelims: General Agriculture ----
    "TA_GEN_AGRI": {
        "Agro-ecosystems, Crops and Crop Protection/Agronomic principles and practices, agro-meteorology": [
            "BASIC_AGRI/Principles of Crop Production", "AGRI_SCI/Agrometeorology"],
        "Agro-ecosystems, Crops and Crop Protection/Dryland farming and agroforestry": [
            "BASIC_AGRI/Principles of Crop Production"],
        "Agro-ecosystems, Crops and Crop Protection/Soil testing and fertility management": ["AGRI_SCI/Soil Science"],
        "Agro-ecosystems, Crops and Crop Protection/"
        "Integrated farming systems, climate change and its impact on Indian agriculture": [
            "BASIC_AGRI/Principles of Crop Production", "AGRI_SCI/Environmental Science"],
        "Agro-ecosystems, Crops and Crop Protection/Cereals, pulses, oilseeds, forage and horticultural crops": [
            "BASIC_AGRI/Principles of Crop Production", "BASIC_AGRI/Horticulture"],
        "Agro-ecosystems, Crops and Crop Protection/"
        "Plant breeding, seed production, tissue culture and plant propagation": [
            "PLANT_SCI/Plant Breeding", "PLANT_SCI/Seed Science and Technology", "BASIC_AGRI/Horticulture"],
        "Agro-ecosystems, Crops and Crop Protection/"
        "Major crop diseases and their management, weeds and their management": ["BASIC_AGRI/Crop Protection"],
        "Animal Science and Fisheries": ["BASIC_AGRI/Animal Husbandry"],
        "Farm Machinery, Post-harvest Technology and Agri-business/"
        "Farm machinery, agri-energy, ergonomics and women-friendly equipment": [
            "FARM_POWER/Sources of Power",
            "FARM_POWER/Tractors and Power Tillers/Human engineering and safety in design of tractors and implements"],
        "Farm Machinery, Post-harvest Technology and Agri-business/Post-harvest technology": [
            "BASIC_AGRI/Post-harvest Care", "BASIC_AGRI/Grain Protection"],
        "Farm Machinery, Post-harvest Technology and Agri-business/"
        "Agri-business, socio-economic aspects, types and systems of farming": [
            "BASIC_AGRI/Distribution and Economic Scenario"],
        "Farm Machinery, Post-harvest Technology and Agri-business/Agricultural price policy and crop insurance": [
            "BASIC_AGRI/Distribution and Economic Scenario"],
        "Agricultural Institutions, Extension and Regulation": ["BASIC_AGRI/Agriculture Extension"],
    },
    # ---- ICAR T-3/T-4 Mains: Field/Farm and Laboratory Technician (Agriculture) ----
    "TA_AGRI_MAINS": {
        "Ecology, Environment and Climate Change": ["AGRI_SCI/Environmental Science", "AGRI_SCI/Agrometeorology"],
        "Agronomy, Cropping and Farming Systems": ["BASIC_AGRI/Principles of Crop Production"],
        "Soil Science and Water Management": ["AGRI_SCI/Soil Science", "IDE/Soil-Water-Plant Relationship",
                                              "SWCE/Watershed Management"],
        "Agricultural Economics and Extension": ["BASIC_AGRI/Distribution and Economic Scenario",
                                                 "BASIC_AGRI/Agriculture Extension"],
        "Agricultural Engineering/Farm power and machinery": [
            "FARM_MACHINERY/Farm Machinery", "FARM_POWER/Sources of Power", "FARM_POWER/Tractors and Power Tillers"],
        "Agricultural Engineering/Soil and water conservation, irrigation and drainage engineering": [
            "SWCE/Soil and Water Erosion", "IDE/Irrigation Water Conveyance and Application Methods",
            "IDE/Agricultural Drainage"],
        "Agricultural Engineering/Agricultural structures and food processing": [
            "APE/Processing of Agricultural Produce", "APE/Storage Systems", "DFE/Preservation of Food"],
        "Agricultural Engineering/Renewable energy and agricultural automation": [
            "RE/Solar Energy", "RE/Biomass and Biogas", "RE/Wind Energy"],
        "Genetics, Plant Breeding and Biotechnology": ["PLANT_SCI/Genetics", "PLANT_SCI/Plant Breeding",
                                                        "BIOTECH/Genetic Engineering", "BIOTECH/Biotechnological Principles"],
        "Seed Science and Intellectual Property": ["PLANT_SCI/Seed Science and Technology"],
        "Plant Physiology and Biochemistry": ["PLANT_SCI/Plant Physiology", "PLANT_SCI/Biochemistry"],
        "Horticulture": ["BASIC_AGRI/Horticulture", "BASIC_AGRI/Post-harvest Care"],
        "Plant Protection": ["BASIC_AGRI/Crop Protection", "BASIC_AGRI/Grain Protection", "PLANT_SCI/Nematology",
                             "BIOTECH/Pathogens and Control", "ENTOMOLOGY/Basic Entomology",
                             "ENTOMOLOGY/Beneficial and Harmful Insects", "ENTOMOLOGY/Economic Entomology",
                             "ENTOMOLOGY/Insect Pest Management", "ENTOMOLOGY/Integrated Pest Management (IPM)",
                             "ENTOMOLOGY/Storage Entomology", "ENTOMOLOGY/Taxonomy", "ENTOMOLOGY/Vertebrate Pests"],
        "Food Science, Nutrition and Food Security": [
            "FOOD_SCI/Food Chemistry and Nutrition", "FOOD_SCI/Food Microbiology", "FOOD_SCI/Food Processing and Preservation",
            "FOOD_SCI/Food Quality, Safety and Packaging", "FOOD_SCI/Technology of Food Products",
            "BIOTECH/Microbes: Beneficial and Harmful"],
    },
    # ---- ICAR T-3/T-4 Mains: Workshop Staff (Agricultural Engineering) ----
    "TA_AE_MAINS": {
        "Engineering Mathematics/Elementary statistics and theory of probability": [
            "ENGG_MATH/Probability and Statistics"],
        "Engineering Mathematics/Differential and integral calculus": ["ENGG_MATH/Calculus"],
        "Engineering Mathematics/Linear algebra and Fourier series": [
            "ENGG_MATH/Linear Algebra", "ENGG_MATH/Calculus/Fourier, Taylor and Maclaurin series"],
        "Engineering Mathematics/Differential equations": ["ENGG_MATH/Differential Equations"],
        "Engineering Mathematics/Vector algebra and vector calculus": ["ENGG_MATH/Vector Calculus"],
        "Engineering Mathematics/Elementary numerical analysis": ["ENGG_MATH/Numerical Methods"],
        "Electric Motors, Instruments, Computers and Power Distribution/"
        "Electric motors: types, performance, selection, installation and maintenance": [
            "RE/Electrical Machines and Rural Electrification", "FARM_POWER/Sources of Power/Mechanical and electrical power"],
        "Electric Motors, Instruments, Computers and Power Distribution/Measuring instruments": [
            "FARM_MACHINERY/Machine Design/Measurement of force, stress, torque, speed, displacement and acceleration"],
        "Electric Motors, Instruments, Computers and Power Distribution/Power distribution": [
            "RE/Electrical Machines and Rural Electrification"],
        "Thermodynamics, Fluid Mechanics and Theory of Machines/Thermodynamic principles": [
            "FARM_POWER/Farm Power/Thermodynamic principles of I.C. engines", "FARM_POWER/Farm Power/I.C. engine cycles"],
        "Thermodynamics, Fluid Mechanics and Theory of Machines/Fluid mechanics": ["SWCE/Fluid Mechanics"],
        "Thermodynamics, Fluid Mechanics and Theory of Machines/Theory of machines": [
            "FARM_MACHINERY/Machine Design/Design and selection of machine elements - gears, pulleys, chains and sprockets, belts",
            "FARM_MACHINERY/Machine Design/Shafts, couplings, keys, bearings and knuckle joints",
            "FARM_POWER/Tractors and Power Tillers/Power transmission - gear trains, differential, final drives and power take-off"],
        "Soil Mechanics, Engineering Mechanics and Strength of Materials/Soil mechanics and soil classification": [
            "SWCE/Soil Mechanics/Engineering properties of soils", "SWCE/Soil Mechanics/Fundamental definitions and relationships",
            "SWCE/Soil Mechanics/Index properties of soils", "SWCE/Soil Mechanics/Permeability and seepage analysis"],
        "Soil Mechanics, Engineering Mechanics and Strength of Materials/Compaction and shear strength of soils": [
            "SWCE/Soil Mechanics/Shear strength and Mohr's circle of stress",
            "SWCE/Soil Mechanics/Active and passive earth pressures", "SWCE/Soil Mechanics/Stability of slopes",
            "SWCE/Soil Mechanics/Terzaghi's one dimensional consolidation theory"],
        "Soil Mechanics, Engineering Mechanics and Strength of Materials/Engineering mechanics": [
            "SOM/Engineering Mechanics"],
        "Soil Mechanics, Engineering Mechanics and Strength of Materials/Strength of materials": [
            "SOM/Strength of Materials"],
        "Farm Machinery, Farm Power and Energy/"
        "Farm mechanization and its role in productivity and profitability of Indian agriculture": [
            "FARM_POWER/Sources of Power/Human and animal power", "FARM_POWER/Sources of Power/Mechanical and electrical power"],
        "Farm Machinery, Farm Power and Energy/"
        "Analysis of forces, design and production of farm machinery and power units": [
            "FARM_MACHINERY/Farm Machinery/Forces acting on a tillage tool", "FARM_MACHINERY/Machine Design"],
        "Farm Machinery, Farm Power and Energy/Mechanics of tillage and traction": [
            "FARM_MACHINERY/Farm Machinery/Soil tillage", "FARM_MACHINERY/Farm Machinery/Forces acting on a tillage tool",
            "FARM_MACHINERY/Farm Machinery/Hitch systems and hitching of tillage implements",
            "FARM_POWER/Tractors and Power Tillers/Traction theory"],
        "Farm Machinery, Farm Power and Energy/Repair and maintenance of farm machines and equipment": [
            "FARM_MACHINERY/Farm Machinery"],
        "Farm Machinery, Farm Power and Energy/Farm engines, tractors and power tillers": [
            "FARM_POWER/Farm Power", "FARM_POWER/Tractors and Power Tillers"],
        "Farm Machinery, Farm Power and Energy/Tractor stability and operator's comfort": [
            "FARM_POWER/Tractors and Power Tillers/Mechanics of tractor chassis",
            "FARM_POWER/Tractors and Power Tillers/Human engineering and safety in design of tractors and implements"],
        "Farm Machinery, Farm Power and Energy/Field capacity and cost analysis": [
            "FARM_MACHINERY/Farm Machinery/Performance parameters - field capacity, efficiency, application rate and losses",
            "FARM_MACHINERY/Farm Machinery/Cost analysis of implements and tractors",
            "FARM_POWER/Farm Power/Performance index and cost analysis"],
        "Farm Machinery, Farm Power and Energy/Test codes and procedure": [
            "FARM_POWER/Tractors and Power Tillers/Tractor tests and performance"],
        "Farm Machinery, Farm Power and Energy/Safety and ergonomic principles": [
            "FARM_POWER/Tractors and Power Tillers/Human engineering and safety in design of tractors and implements"],
        "Farm Machinery, Farm Power and Energy/Role of energy in economic development; solar, wind and bio-energy": [
            "RE/Solar Energy", "RE/Wind Energy", "RE/Biomass and Biogas", SOLAR_WIND_BIOMASS],
        "Farm Machinery, Farm Power and Energy/Biogas plants and gasifiers": ["RE/Biomass and Biogas"],
        "Farm Machinery, Farm Power and Energy/Biofuels from biomass": [
            "RE/Biomass and Biogas", "FARM_POWER/Sources of Power/Bio-fuels"],
        "Farm Machinery, Farm Power and Energy/Collection, characterization and storage of biomass": [
            "RE/Biomass and Biogas"],
        "Farm Machinery, Farm Power and Energy/Solar cookers and solar refrigerators": ["RE/Solar Energy"],
        "Agricultural Processing and Food Engineering/Biochemical and engineering properties of biological materials": [
            "APE/Engineering Properties of Agricultural Produce"],
        "Agricultural Processing and Food Engineering/Quality control and safety of raw and finished products": [
            "FOOD_SCI/Food Quality, Safety and Packaging"],
        "Agricultural Processing and Food Engineering/"
        "Drying, milling, separation and storage of agricultural produce and by-products": [
            "APE/Evaporation and Drying", "APE/Size Reduction and Material Handling", "APE/Storage Systems"],
        "Agricultural Processing and Food Engineering/Material handling equipment and operations": [
            "APE/Size Reduction and Material Handling/Pneumatic, bucket, screw and belt conveying"],
        "Agricultural Processing and Food Engineering/Heating and cooling load calculation": [
            "DFE/Heat and Mass Transfer", "DFE/Preservation of Food/Refrigeration and cold storage basics and applications"],
        "Agricultural Processing and Food Engineering/Seed processing practices and equipment": [
            "APE/Processing of Agricultural Produce/Processing of seeds and spices",
            "APE/Size Reduction and Material Handling/Cleaning and grading"],
        "Agricultural Processing and Food Engineering/Food preservation methods and product development": [
            "DFE/Preservation of Food", "APE/Processing of Agricultural Produce"],
        "Agricultural Processing and Food Engineering/Refrigeration and air conditioning, cold stores": [
            "DFE/Preservation of Food/Refrigeration and cold storage basics and applications",
            "DFE/Preservation of Food/Preservation of food by cooling and freezing",
            "APE/Storage Systems/Perishable food storage"],
        "Soil and Water Engineering/Surveying and levelling": ["SWCE/Surveying and Leveling"],
        "Soil and Water Engineering/Hydrology": ["SWCE/Hydrology"],
        "Soil and Water Engineering/Water resources in India and efficiency in water use": [
            "IDE/Irrigation Water Conveyance and Application Methods/Irrigation efficiencies"],
        "Soil and Water Engineering/Irrigation systems and equipment, water conveyance and its efficiency": [
            "IDE/Irrigation Water Conveyance and Application Methods"],
        "Soil and Water Engineering/Soil-plant-water relationship": ["IDE/Soil-Water-Plant Relationship"],
        "Soil and Water Engineering/Evaporation and water requirement of crops": [
            "IDE/Soil-Water-Plant Relationship", "SWCE/Hydrology/Meteorological parameters and their measurement"],
        "Soil and Water Engineering/Water harvesting, farm ponds and reservoirs": [
            "SWCE/Watershed Management/Rainwater harvesting", "SWCE/Watershed Management/Check dams and farm ponds",
            "SWCE/Hydrology/Flood routing - reservoir and channel routing"],
        "Soil and Water Engineering/Command area development": [
            "IDE/Irrigation Water Conveyance and Application Methods/Design of irrigation channels and underground pipelines"],
        "Soil and Water Engineering/Land use capability classification": [
            "SWCE/Watershed Management/Land use capability classification"],
        "Soil and Water Engineering/Groundwater development, wells and pumping equipment": [
            "IDE/Groundwater Hydrology", "IDE/Wells and Pumps"],
        "Soil and Water Engineering/Soil erosion and its control": ["SWCE/Soil and Water Erosion"],
        "Soil and Water Engineering/Land shaping and grading equipment and practices": [
            "SWCE/Surveying and Leveling/Computation of areas and volumes", "SWCE/Soil and Water Erosion/Terraces and bunds"],
        "Soil and Water Engineering/Hydraulic structures": [
            "SWCE/Soil and Water Erosion/Gully control structures - drop, drop inlet and chute spillways",
            "SWCE/Soil and Water Erosion/Earthen dams", *WEIRS],
        "Soil and Water Engineering/Drainage of irrigated and humid areas": ["IDE/Agricultural Drainage"],
        "Soil and Water Engineering/Salt balance and reclamation of saline and alkaline soils": [
            "IDE/Agricultural Drainage/Leaching requirement and salinity control",
            "IDE/Agricultural Drainage/Irrigation and drainage water quality and reuse"],
    },
}

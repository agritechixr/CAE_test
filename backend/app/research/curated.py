"""The starting list of research papers (checked against arXiv and Crossref on 2026-12-22): citation, link and our
own note on why each matters. Load with `python -m app.research.curated` (adds the ones not yet in the table)."""
from app.core import clock
from app.models import ResearchPaper

M, CV, VLM, SAT, IRR, SWC, REV = ("Farm machinery and robotics", "Computer vision", "Vision-language and AI models",
                                  "Satellite and remote sensing", "Irrigation and water management",
                                  "Soil and water conservation", "Reviews and surveys")
AX = "https://arxiv.org/abs/"
PAPERS = [  # (topic, featured, title, authors, venue, year, url, note)
 (M, False, "Agricultural Robotics: The Future of Robotic Agriculture", "Tom Duckett, Simon Pearson, Simon Blackmore et al.",
  "UK-RAS white paper", 2018, AX + "1806.06762",
  "A roadmap for robots on farms: autonomous tractors, robotic weeding and harvesting, crop monitoring, and the sensing and safety research needed to get there."),
 (M, True, "A Survey of Robotic Harvesting Systems and Enabling Technologies", "Leonidas Droukas, Zoe Doulgeri, Nikolaos L. Tsakiridis et al.",
  "Journal of Intelligent & Robotic Systems", 2023, AX + "2207.10457",
  "Reviews ground robots for farm work, mainly harvesting. Most work is on crop detection and vision-based field navigation; apples, strawberries, tomatoes and sweet peppers are the crops studied most."),
 (M, False, "Towards Agrobots: Trajectory Control of an Autonomous Tractor Using Type-2 Fuzzy Logic Controllers",
  "Erdal Kayacan, Erkan Kayacan, Herman Ramon et al.", "IEEE/ASME Transactions on Mechatronics", 2015, AX + "2104.04123",
  "Keeps an autonomous tractor on its path: a PID loop holds the speed while a PD controller and a type-2 fuzzy neural network steer it."),
 (M, False, "Real-time windrow detection from onboard tractor sensors for automated following",
  "Lorenz Gunreben, Nico Heider, Sebastian Zürner et al.", "arXiv preprint", 2026, AX + "2604.24628",
  "An open stereo-camera and LiDAR dataset recorded from a tractor during baling, with a real-time (over 20 Hz) method that finds the hay windrow so the tractor can follow it automatically."),
 (CV, True, "Using Deep Learning for Image-Based Plant Disease Detection", "Sharada P. Mohanty, David P. Hughes, Marcel Salathé",
  "Frontiers in Plant Science", 2016, AX + "1604.03169",
  "A deep CNN trained on 54,306 leaf images (14 crops, 26 diseases) reached 99.35% accuracy on held-out images: the paper that showed phone-based disease diagnosis is possible."),
 (CV, False, "An open access repository of images on plant health to enable the development of mobile disease diagnostics",
  "David P. Hughes, Marcel Salathé", "arXiv preprint", 2015, AX + "1511.08060",
  "Introduced PlantVillage, the open library of healthy and diseased leaf images that most plant-disease AI models are still trained and tested on."),
 (CV, False, "PlantDoc: A Dataset for Visual Plant Disease Detection", "Davinder Singh, Naman Jain, Pranjali Jain et al.",
  "ACM CoDS-COMAD", 2020, AX + "1911.10317",
  "2,598 real-field (not lab) images of 13 plant species and up to 17 disease classes, from an Indian team; plant diseases are estimated to cost India about 35% of yearly crop yield."),
 (CV, False, "DeepWeeds: A Multiclass Weed Species Image Dataset for Deep Learning", "Alex Olsen, Dmitry A. Konovalov, Bronson Philippa et al.",
  "Scientific Reports", 2019, AX + "1810.05726",
  "The first large public multiclass image dataset of weed species from Australian rangelands, for training deep-learning weed classifiers for robotic weed control."),
 (CV, False, "Global Wheat Head Detection (GWHD) dataset", "Etienne David, Simon Madec, Pouria Sadeghi-Tehran et al.",
  "Plant Phenomics", 2020, AX + "2005.02162",
  "A large, varied set of labelled wheat field images from several countries for training and comparing wheat-head detectors, used to estimate head density and other yield traits."),
 (VLM, False, "AgroGPT: Efficient Agricultural Vision-Language Model with Expert Tuning", "Muhammad Awais, Ali Husain Salem Abdulla Alharthi, Amandeep Kumar et al.",
  "arXiv preprint", 2024, AX + "2410.08405",
  "Builds instruction-tuning data for agriculture from image-only datasets and uses it to train AgroGPT, a conversational model that answers questions about crop images."),
 (VLM, True, "AgroBench: Vision-Language Model Benchmark in Agriculture", "Risa Shinoda, Nakamasa Inoue, Hirokatsu Kataoka et al.",
  "arXiv preprint", 2025, AX + "2507.20519",
  "A benchmark labelled by expert agronomists that tests vision-language models on seven agricultural topics across 203 crop categories: a way to measure how far AI 'agronomists' have come."),
 (VLM, False, "AgriBench: A Hierarchical Agriculture Benchmark for Multimodal Large Language Models", "Yutong Zhou, Masahiro Ryo",
  "arXiv preprint", 2024, AX + "2412.00465",
  "The first benchmark for multimodal large language models in agriculture, with MM-LUCAS: 1,784 landscape images with land-use and land-cover labels from the EU's LUCAS survey."),
 (VLM, False, "Leveraging Vision Language Models for Specialized Agricultural Tasks", "Muhammad Arbab Arshad, Talukder Zaki Jubery, Tirtho Roy et al.",
  "arXiv preprint", 2024, AX + "2407.19617",
  "AgEval: tests general vision-language models on 12 plant-stress phenotyping tasks and shows how well they do with only a few labelled examples."),
 (VLM, False, "Large Language Models and Foundation Models in Smart Agriculture: Basics, Opportunities, and Challenges",
  "Jiajia Li, Mingle Xu, Lirong Xiang et al.", "arXiv preprint", 2023, AX + "2308.06668",
  "Explains large language and foundation models for farming: how they reduce the need for big labelled datasets, and what is still needed before they are used widely."),
 (SAT, False, "Agriculture-Vision: A Large Aerial Image Database for Agricultural Pattern Analysis", "Mang Tik Chiu, Xingqian Xu, Yunchao Wei et al.",
  "CVPR", 2020, AX + "2001.01306",
  "A large aerial farmland image database with labelled field patterns such as weed clusters, nutrient deficiency, standing water and planter skips, for segmentation models."),
 (SAT, True, "Foundation Models for Generalist Geospatial Artificial Intelligence", "Johannes Jakubik, Sujit Roy, C. E. Phillips et al.",
  "arXiv preprint (NASA and IBM)", 2023, AX + "2310.18660",
  "Prithvi, a geospatial foundation model pre-trained on over 1 TB of multispectral satellite data, which can be fine-tuned with little labelled data for crop mapping, flood mapping and more."),
 (SAT, False, "SatMAE: Pre-training Transformers for Temporal and Multi-Spectral Satellite Imagery", "Yezhen Cong, Samar Khanna, Chenlin Meng et al.",
  "NeurIPS", 2022, AX + "2207.08051",
  "Adapts masked-autoencoder pre-training to satellite images, using their time series and spectral bands, so models can learn from plentiful unlabelled imagery."),
 (SAT, False, "BreizhCrops: A Time Series Dataset for Crop Type Mapping", "Marc Rußwurm, Charlotte Pelletier, Maximilian Zollner et al.",
  "ISPRS Archives", 2020, AX + "1905.11893",
  "A benchmark for identifying field crops from Sentinel-2 time series in Brittany, France, comparing seven deep networks with a Random Forest baseline."),
 (SAT, False, "Panoptic Segmentation of Satellite Image Time Series with Convolutional Temporal Attention Networks",
  "Vivien Sainte Fare Garnot, Loic Landrieu", "ICCV", 2021, AX + "2107.07933",
  "The first end-to-end method that outlines each farm parcel and names its crop from a season of satellite images, using how crops change through the season (PASTIS dataset)."),
 (IRR, True, "Crop evapotranspiration: Guidelines for computing crop water requirements (FAO Irrigation and Drainage Paper 56)",
  "Richard G. Allen, Luis S. Pereira, Dirk Raes, Martin Smith", "FAO, Rome", 1998, "https://www.fao.org/4/x0490e/x0490e00.htm",
  "The standard guide to crop water requirement: the FAO Penman-Monteith equation for reference evapotranspiration (ET0) and crop coefficients (Kc). The basis of irrigation scheduling worldwide."),
 (IRR, False, "Optimizing Irrigation Efficiency using Deep Reinforcement Learning in the Field", "Xianzhong Ding, Wan Du",
  "arXiv preprint", 2023, AX + "2304.01435",
  "DRLIC: an irrigation controller that learns with deep reinforcement learning to predict soil-moisture loss and decide when and how much to irrigate, tested in a real field."),
 (IRR, False, "IrrMap: A Large-Scale Comprehensive Dataset for Irrigation Method Mapping", "Nibir Chandra Mandal, Oishee Bintey Hoque, Abhijin Adiga et al.",
  "arXiv preprint", 2025, AX + "2505.08273",
  "1.1 million Landsat and Sentinel image patches covering about 1.69 million farms in the western USA (2013-2023), for mapping which irrigation method each field uses."),
 (IRR, False, "A multiscale spatiotemporal approach for smallholder irrigation detection", "Terence Conlon, Christopher Small, Vijay Modi",
  "arXiv preprint", 2022, AX + "2202.04239",
  "Finds irrigated smallholder fields from space by combining MODIS 250 m vegetation-index time series with 10 m Sentinel-2 images, even where few ground labels exist."),
 (SWC, True, "An assessment of the global impact of 21st century land use change on soil erosion", "Pasquale Borrelli, David A. Robinson, Larissa R. Fleischer et al.",
  "Nature Communications", 2017, "https://doi.org/10.1038/s41467-017-02142-7",
  "A global, high-resolution estimate of soil erosion by water with a RUSLE-based model, showing how land-use change, mainly cropland expansion, is increasing erosion."),
 (SWC, False, "Towards the reproducibility in soil erosion modeling: a new Pan-European soil erosion map", "Claudio Bosco, Daniele de Rigo, Olivier Dewitte et al.",
  "arXiv preprint", 2014, AX + "1402.3847",
  "A Pan-European map of soil erosion by water, and why erosion models must be harmonised and reproducible: different methods give very different rates for the same area."),
 (SWC, False, "MIS-ME: A Multi-modal Framework for Soil Moisture Estimation", "Mohammed Rakib, Adil Aman Mohammed, D. Cole Diggins et al.",
  "arXiv preprint", 2024, AX + "2408.00963",
  "Estimates soil moisture from smartphone photos of the field together with weather data: a cheap alternative to sensors and aerial images for planning irrigation."),
 (REV, False, "Deep learning in agriculture: A survey", "Andreas Kamilaris, Francesc X. Prenafeta-Boldú",
  "Computers and Electronics in Agriculture", 2018, AX + "1807.11809",
  "Surveys 40 studies that use deep learning in agriculture and food production: the problems, models, data and accuracy. A good first read on AI in agriculture."),
]


def load(db) -> int:
    known = set(db.scalars(ResearchPaper.__table__.select().with_only_columns(ResearchPaper.url)))
    now, added = clock.now(), 0
    for topic, featured, title, authors, venue, year, url, note in PAPERS:
        if url in known:
            continue
        db.add(ResearchPaper(source="curated", topic=topic, featured=featured, title=title, authors=authors, venue=venue,
                             year=year, url=url, summary=note, status="approved", found_at=now, decided_at=now))
        added += 1
    db.commit()
    return added


if __name__ == "__main__":
    from app.core.db import SessionLocal
    with SessionLocal() as session:
        print(load(session), "papers added")

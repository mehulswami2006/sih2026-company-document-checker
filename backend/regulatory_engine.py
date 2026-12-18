"""
regulatory_engine.py — ClearPath

Rule-based approval catalogue for Maharashtra-based industries.
Contains 28+ approval types spanning central, state, and municipal authorities.

No AI required — pure data + filtering logic.
"""
from __future__ import annotations

# Master Approval Catalogue
# Field reference:
#   code              : unique string identifier
#   name              : display name
#   authority         : issuing body
#   authority_type    : 'central' | 'state' | 'municipal'
#   applicable_sectors: list of sector strings OR ['all']
#   applicable_stages : list of stage strings OR ['all']
#   applicable_entity_types: list of entity_type strings OR ['all']
#   applicable_sizes  : list of size strings OR ['all']
#   sla_days          : statutory processing deadline in calendar days
#   fee_range         : human-readable fee string
#   online_portal     : primary online URL
#   required_documents: list of document names
#   description       : plain-English summary
#   is_mandatory      : bool
#   renewal_period_years: int | None (None = one-time / perpetual)
#   tags              : list of keyword tags

APPROVAL_CATALOGUE: list[dict] = [
    # ── Central / Cross-sector ──────────────────────────────────────────────

    {
        "code": "GST-001",
        "name": "GST Registration",
        "authority": "GST Department / GSTN Portal",
        "authority_type": "central",
        "applicable_sectors": ["all"],
        "applicable_stages": ["greenfield", "expansion"],
        "applicable_entity_types": ["all"],
        "applicable_sizes": ["all"],
        "sla_days": 7,
        "fee_range": "Free",
        "online_portal": "https://www.gst.gov.in",
        "required_documents": [
            "PAN Card",
            "Aadhaar Card",
            "Business Registration Proof",
            "Bank Account Details",
            "Address Proof of Business Place",
            "Authorised Signatory Photograph",
        ],
        "description": (
            "Goods and Services Tax registration mandatory for businesses "
            "with turnover above the threshold (₹20 L for services, ₹40 L for goods)."
        ),
        "is_mandatory": True,
        "renewal_period_years": None,
        "tags": ["tax", "central", "universal"],
    },
    {
        "code": "PAN-001",
        "name": "PAN (Permanent Account Number) for Business",
        "authority": "Income Tax Department / NSDL-UTIITSL",
        "authority_type": "central",
        "applicable_sectors": ["all"],
        "applicable_stages": ["all"],
        "applicable_entity_types": ["proprietorship", "pvt_ltd", "llp", "partnership"],
        "applicable_sizes": ["all"],
        "sla_days": 15,
        "fee_range": "₹107",
        "online_portal": "https://www.incometaxindiaefiling.gov.in",
        "required_documents": [
            "Incorporation Certificate / Partnership Deed",
            "Address Proof of Entity",
            "Identity Proof of Authorised Signatory",
        ],
        "description": (
            "Permanent Account Number required for all business entities for "
            "tax filing, banking, and regulatory compliances."
        ),
        "is_mandatory": True,
        "renewal_period_years": None,
        "tags": ["tax", "central", "identity"],
    },
    {
        "code": "TAN-001",
        "name": "TAN (Tax Deduction Account Number)",
        "authority": "Income Tax Department / NSDL",
        "authority_type": "central",
        "applicable_sectors": ["all"],
        "applicable_stages": ["greenfield", "expansion"],
        "applicable_entity_types": ["pvt_ltd", "llp", "partnership"],
        "applicable_sizes": ["small", "medium", "large"],
        "sla_days": 10,
        "fee_range": "₹65",
        "online_portal": "https://tin.tin.nsdl.com",
        "required_documents": [
            "PAN Card",
            "Business Registration Proof",
            "Address Proof",
        ],
        "description": (
            "Required for entities that deduct or collect tax at source (TDS/TCS) "
            "while making salary, rent, professional, or contractor payments."
        ),
        "is_mandatory": True,
        "renewal_period_years": None,
        "tags": ["tax", "central", "tds"],
    },
    {
        "code": "MSME-001",
        "name": "MSME Udyam Registration",
        "authority": "Ministry of MSME / Udyam Portal",
        "authority_type": "central",
        "applicable_sectors": ["manufacturing", "food", "retail", "logistics"],
        "applicable_stages": ["greenfield", "expansion"],
        "applicable_entity_types": ["all"],
        "applicable_sizes": ["micro", "small", "medium"],
        "sla_days": 1,
        "fee_range": "Free",
        "online_portal": "https://udyamregistration.gov.in",
        "required_documents": [
            "Aadhaar Card of Proprietor / Director",
            "PAN Card",
            "GSTIN (if applicable)",
            "Bank Account Details",
        ],
        "description": (
            "Self-certification-based registration on the Udyam portal that "
            "qualifies a business for MSME benefits, subsidies, and priority sector lending."
        ),
        "is_mandatory": False,
        "renewal_period_years": None,
        "tags": ["msme", "central", "subsidy"],
    },
    {
        "code": "EPF-001",
        "name": "EPF (Employees' Provident Fund) Registration",
        "authority": "EPFO — Employees' Provident Fund Organisation",
        "authority_type": "central",
        "applicable_sectors": ["all"],
        "applicable_stages": ["greenfield", "expansion"],
        "applicable_entity_types": ["pvt_ltd", "llp", "partnership", "proprietorship"],
        "applicable_sizes": ["small", "medium", "large"],
        "sla_days": 7,
        "fee_range": "Free",
        "online_portal": "https://www.epfindia.gov.in",
        "required_documents": [
            "PAN Card",
            "Certificate of Incorporation / Partnership Deed",
            "Bank Account Details",
            "List of Employees with Salary Details",
            "Address Proof",
        ],
        "description": (
            "Mandatory for establishments employing 20 or more employees. "
            "Employer contributes 12% of basic wages; employee contributes 12%."
        ),
        "is_mandatory": True,
        "renewal_period_years": None,
        "tags": ["employment", "central", "provident-fund"],
    },
    {
        "code": "ESIC-001",
        "name": "ESIC (Employees' State Insurance) Registration",
        "authority": "ESIC — Employees' State Insurance Corporation",
        "authority_type": "central",
        "applicable_sectors": ["all"],
        "applicable_stages": ["greenfield", "expansion"],
        "applicable_entity_types": ["pvt_ltd", "llp", "partnership", "proprietorship"],
        "applicable_sizes": ["small", "medium", "large"],
        "sla_days": 7,
        "fee_range": "Free",
        "online_portal": "https://www.esic.in",
        "required_documents": [
            "PAN Card",
            "Certificate of Incorporation",
            "Bank Account Details",
            "List of Employees",
            "Address Proof",
        ],
        "description": (
            "Mandatory for establishments employing 10 or more employees earning "
            "≤ ₹21,000/month. Covers medical, sickness, maternity, and disability benefits."
        ),
        "is_mandatory": True,
        "renewal_period_years": None,
        "tags": ["employment", "central", "insurance"],
    },
    {
        "code": "PT-001",
        "name": "Professional Tax Registration (Maharashtra)",
        "authority": "Maharashtra State Tax on Professions, Trades, Callings and Employments",
        "authority_type": "state",
        "applicable_sectors": ["all"],
        "applicable_stages": ["greenfield", "expansion"],
        "applicable_entity_types": ["all"],
        "applicable_sizes": ["all"],
        "sla_days": 30,
        "fee_range": "₹2,500 per year (employer contribution)",
        "online_portal": "https://mahagst.gov.in",
        "required_documents": [
            "PAN Card",
            "Certificate of Incorporation / Partnership Deed",
            "Aadhaar Card of Proprietor / Directors",
            "Salary Register",
            "Bank Account Details",
        ],
        "description": (
            "Maharashtra-specific levy on professions and employment. "
            "Employer must register and deduct professional tax from employees' salaries."
        ),
        "is_mandatory": True,
        "renewal_period_years": 1,
        "tags": ["tax", "state", "maharashtra", "employment"],
    },
    {
        "code": "IEC-001",
        "name": "IEC (Import Export Code)",
        "authority": "DGFT — Directorate General of Foreign Trade",
        "authority_type": "central",
        "applicable_sectors": ["manufacturing", "food", "retail", "logistics"],
        "applicable_stages": ["greenfield", "expansion"],
        "applicable_entity_types": ["all"],
        "applicable_sizes": ["all"],
        "sla_days": 2,
        "fee_range": "₹500",
        "online_portal": "https://www.dgft.gov.in",
        "required_documents": [
            "PAN Card",
            "Certificate of Incorporation / Partnership Deed",
            "Bank Certificate / Cancelled Cheque",
            "Address Proof",
            "Digital Signature Certificate (DSC)",
        ],
        "description": (
            "10-digit code mandatory for businesses engaged in import or export "
            "of goods and services from/to India."
        ),
        "is_mandatory": False,
        "renewal_period_years": None,
        "tags": ["trade", "central", "import", "export"],
    },

    # ── Food / FSSAI ────────────────────────────────────────────────────────

    {
        "code": "FSSAI-ST",
        "name": "FSSAI State License",
        "authority": "FSSAI — Food Safety and Standards Authority of India (State)",
        "authority_type": "state",
        "applicable_sectors": ["food"],
        "applicable_stages": ["greenfield", "expansion", "renewal"],
        "applicable_entity_types": ["all"],
        "applicable_sizes": ["micro", "small"],
        "sla_days": 30,
        "fee_range": "₹2,000 – ₹5,000 per year",
        "online_portal": "https://foscos.fssai.gov.in",
        "required_documents": [
            "Form B (Application)",
            "Blueprint / Layout Plan of Premises",
            "List of Food Products to be Manufactured",
            "Water Analysis Report",
            "NOC from Municipality",
            "Proof of Premises Ownership / Rent Agreement",
            "ID and Address Proof of Partners / Directors",
        ],
        "description": (
            "Required for food businesses with turnover between ₹12 L and ₹20 Cr. "
            "Covers manufacturing, processing, storage, distribution, and retail."
        ),
        "is_mandatory": True,
        "renewal_period_years": 5,
        "tags": ["food", "state", "fssai", "license"],
    },
    {
        "code": "FSSAI-CN",
        "name": "FSSAI Central License",
        "authority": "FSSAI — Food Safety and Standards Authority of India (Central)",
        "authority_type": "central",
        "applicable_sectors": ["food"],
        "applicable_stages": ["greenfield", "expansion", "renewal"],
        "applicable_entity_types": ["pvt_ltd", "llp", "partnership"],
        "applicable_sizes": ["medium", "large"],
        "sla_days": 30,
        "fee_range": "₹7,500 per year",
        "online_portal": "https://foscos.fssai.gov.in",
        "required_documents": [
            "Form B (Application)",
            "Blueprint / Layout Plan",
            "List of Products",
            "Water Analysis Report",
            "Certificate of Incorporation",
            "Partnership Deed / MoA and AoA",
            "Food Safety Management Plan",
            "List of Technical Staff",
        ],
        "description": (
            "Required for food businesses with annual turnover above ₹20 Cr, "
            "operating in multiple states, or involved in export/import."
        ),
        "is_mandatory": True,
        "renewal_period_years": 5,
        "tags": ["food", "central", "fssai", "license"],
    },

    # ── Manufacturing / Factory ─────────────────────────────────────────────

    {
        "code": "FAC-001",
        "name": "Factory License (Maharashtra Factories Act 1948)",
        "authority": "Maharashtra Directorate of Industrial Safety and Health (DISH)",
        "authority_type": "state",
        "applicable_sectors": ["manufacturing", "food"],
        "applicable_stages": ["greenfield", "expansion", "renewal"],
        "applicable_entity_types": ["all"],
        "applicable_sizes": ["all"],
        "sla_days": 45,
        "fee_range": "₹1,000 – ₹50,000 (based on worker count and HP of machinery)",
        "online_portal": "https://dish.maharashtra.gov.in",
        "required_documents": [
            "Form 2 — Application for Factory Registration",
            "Site Plan and Factory Layout",
            "List of Machinery with HP ratings",
            "NOC from Local Authority (MIDC / Gram Panchayat / Municipality)",
            "Pollution Control NOC (MPCB)",
            "Certificate of Structural Stability",
            "Proof of Ownership / Lease of Land",
            "Fire NOC",
        ],
        "description": (
            "Mandatory for premises employing 10+ workers (with power) or 20+ workers "
            "(without power). Renewed annually under the Factories Act 1948."
        ),
        "is_mandatory": True,
        "renewal_period_years": 1,
        "tags": ["manufacturing", "state", "factory", "safety"],
    },
    {
        "code": "BIS-001",
        "name": "BIS Certification (ISI Mark / CRS)",
        "authority": "BIS — Bureau of Indian Standards",
        "authority_type": "central",
        "applicable_sectors": ["manufacturing"],
        "applicable_stages": ["greenfield", "expansion"],
        "applicable_entity_types": ["all"],
        "applicable_sizes": ["small", "medium", "large"],
        "sla_days": 90,
        "fee_range": "₹1,000 – ₹25,000 application fee + marking fee",
        "online_portal": "https://www.bis.gov.in",
        "required_documents": [
            "Application Form",
            "Product Test Reports from BIS-recognized Lab",
            "Manufacturing Process Description",
            "Quality Control Plan",
            "List of Raw Materials and Suppliers",
            "Factory Layout Plan",
        ],
        "description": (
            "ISI mark or Compulsory Registration Scheme (CRS) certification required "
            "for products notified under mandatory BIS standards (electronics, steel, cement, etc.)."
        ),
        "is_mandatory": False,
        "renewal_period_years": 1,
        "tags": ["manufacturing", "central", "quality", "standard"],
    },

    # ── Environment / Pollution ─────────────────────────────────────────────

    {
        "code": "MPCB-CE",
        "name": "MPCB Consent to Establish (CTE)",
        "authority": "MPCB — Maharashtra Pollution Control Board",
        "authority_type": "state",
        "applicable_sectors": ["manufacturing", "food", "construction"],
        "applicable_stages": ["greenfield"],
        "applicable_entity_types": ["all"],
        "applicable_sizes": ["all"],
        "sla_days": 120,
        "fee_range": "₹5,000 – ₹5,00,000 (based on category & capital investment)",
        "online_portal": "https://mpcb.gov.in",
        "required_documents": [
            "Form I — Application",
            "Site Plan and Layout",
            "Details of Raw Materials and Finished Products",
            "Air Pollution Control Measures Plan",
            "Water Pollution Control Measures Plan",
            "Solid Waste Management Plan",
            "EIA Report (if applicable)",
        ],
        "description": (
            "Prior permission from MPCB before establishing an industry that may "
            "cause air or water pollution. Mandatory before construction begins."
        ),
        "is_mandatory": True,
        "renewal_period_years": None,
        "tags": ["environment", "state", "mpcb", "pollution"],
    },
    {
        "code": "MPCB-CO",
        "name": "MPCB Consent to Operate (CTO)",
        "authority": "MPCB — Maharashtra Pollution Control Board",
        "authority_type": "state",
        "applicable_sectors": ["manufacturing", "food", "construction"],
        "applicable_stages": ["greenfield", "expansion", "renewal"],
        "applicable_entity_types": ["all"],
        "applicable_sizes": ["all"],
        "sla_days": 120,
        "fee_range": "₹5,000 – ₹5,00,000",
        "online_portal": "https://mpcb.gov.in",
        "required_documents": [
            "Form II — Application for CTO",
            "Copy of CTE",
            "Test Reports of Pollution Control Equipment",
            "Compliance Report to CTE Conditions",
            "Effluent Treatment Plant (ETP) Details",
        ],
        "description": (
            "Permission to commence operations after establishment. "
            "Must be renewed every 5 years (or annually for Red category industries)."
        ),
        "is_mandatory": True,
        "renewal_period_years": 5,
        "tags": ["environment", "state", "mpcb", "pollution", "operate"],
    },
    {
        "code": "ENV-EC",
        "name": "Environmental Clearance (MoEFCC / SEAC)",
        "authority": "MoEFCC — Ministry of Environment, Forest and Climate Change / SEAC Maharashtra",
        "authority_type": "central",
        "applicable_sectors": ["manufacturing", "construction"],
        "applicable_stages": ["greenfield", "expansion"],
        "applicable_entity_types": ["pvt_ltd", "llp", "partnership"],
        "applicable_sizes": ["medium", "large"],
        "sla_days": 180,
        "fee_range": "₹10,000 – ₹5,00,000",
        "online_portal": "https://parivesh.nic.in",
        "required_documents": [
            "Form 1 — Application for EC",
            "Pre-Feasibility Report",
            "Environmental Impact Assessment (EIA) Report",
            "Environmental Management Plan (EMP)",
            "Public Hearing Records",
            "Consent from Local Body",
        ],
        "description": (
            "Statutory environmental clearance required for projects listed in "
            "Schedule of EIA Notification 2006 (Category A and B projects)."
        ),
        "is_mandatory": False,
        "renewal_period_years": None,
        "tags": ["environment", "central", "eia", "clearance"],
    },

    # ── Fire & Safety ───────────────────────────────────────────────────────

    {
        "code": "FIRE-001",
        "name": "Fire NOC (No Objection Certificate)",
        "authority": "Maharashtra Fire Services / District Fire Officer",
        "authority_type": "state",
        "applicable_sectors": ["manufacturing", "food", "construction", "retail", "it", "logistics"],
        "applicable_stages": ["greenfield", "expansion"],
        "applicable_entity_types": ["all"],
        "applicable_sizes": ["all"],
        "sla_days": 30,
        "fee_range": "₹1,000 – ₹50,000 (based on building area)",
        "online_portal": "https://maharashtra.gov.in",
        "required_documents": [
            "Building Plan showing fire exits, sprinklers, etc.",
            "Fire Extinguisher Installation Proof",
            "Fire Alarm System Certificate",
            "NOC from Builder / Landowner",
            "Occupancy Certificate (if existing building)",
        ],
        "description": (
            "Certificate confirming the premises meets fire safety norms. "
            "Required before occupying any building above specified area or height."
        ),
        "is_mandatory": True,
        "renewal_period_years": 1,
        "tags": ["safety", "state", "fire", "building"],
    },

    # ── Construction / Building ─────────────────────────────────────────────

    {
        "code": "BUILD-001",
        "name": "Building Plan Approval",
        "authority": "Municipal Corporation / MIDC / Gram Panchayat",
        "authority_type": "municipal",
        "applicable_sectors": ["manufacturing", "food", "construction", "it", "retail"],
        "applicable_stages": ["greenfield"],
        "applicable_entity_types": ["all"],
        "applicable_sizes": ["all"],
        "sla_days": 60,
        "fee_range": "₹5,000 – ₹5,00,000 (based on FSI and area)",
        "online_portal": "https://buildingplan.mahaonline.gov.in",
        "required_documents": [
            "Title Deed / Lease Agreement of Land",
            "Survey / 7/12 Extract",
            "Architect-certified Building Plans",
            "Soil Report",
            "Structural Engineer's Certificate",
            "DP Remark / Zone Certificate",
            "NOC from Electricity Company (MSEDCL)",
        ],
        "description": (
            "Approval of construction plans from the local planning authority "
            "before commencement of any building construction or major renovation."
        ),
        "is_mandatory": True,
        "renewal_period_years": None,
        "tags": ["construction", "municipal", "building", "plan"],
    },
    {
        "code": "OCC-001",
        "name": "Occupancy Certificate",
        "authority": "Municipal Corporation / Local Planning Authority",
        "authority_type": "municipal",
        "applicable_sectors": ["manufacturing", "food", "construction", "it", "retail", "logistics"],
        "applicable_stages": ["greenfield"],
        "applicable_entity_types": ["all"],
        "applicable_sizes": ["all"],
        "sla_days": 30,
        "fee_range": "₹2,000 – ₹50,000",
        "online_portal": "https://buildingplan.mahaonline.gov.in",
        "required_documents": [
            "Completion Certificate from Architect",
            "Structural Stability Certificate",
            "Fire NOC",
            "Water and Electricity Connection Proof",
            "Approved Building Plan Copy",
            "Photographs of Completed Structure",
        ],
        "description": (
            "Certificate issued by local authority after verifying the building "
            "has been constructed as per approved plans. Mandatory before occupation."
        ),
        "is_mandatory": True,
        "renewal_period_years": None,
        "tags": ["construction", "municipal", "occupancy", "building"],
    },

    # ── Local Body / Trade ──────────────────────────────────────────────────

    {
        "code": "TRADE-001",
        "name": "Trade License (Municipal)",
        "authority": "Municipal Corporation / Nagar Panchayat",
        "authority_type": "municipal",
        "applicable_sectors": ["all"],
        "applicable_stages": ["greenfield", "expansion", "renewal"],
        "applicable_entity_types": ["all"],
        "applicable_sizes": ["all"],
        "sla_days": 30,
        "fee_range": "₹500 – ₹25,000 per year",
        "online_portal": "https://mahaonline.gov.in",
        "required_documents": [
            "Application Form",
            "Address Proof of Business Premises",
            "Identity Proof of Owner / Director",
            "Rent Agreement (if rented)",
            "NOC from Owner (if rented)",
            "Property Tax Receipt",
            "Layout Plan of Business Premises",
        ],
        "description": (
            "License issued by the local municipal body to authorize carrying out "
            "a trade, profession, or occupation within its jurisdiction."
        ),
        "is_mandatory": True,
        "renewal_period_years": 1,
        "tags": ["trade", "municipal", "local-body"],
    },
    {
        "code": "SHOP-001",
        "name": "Shops and Establishments Registration (Maharashtra)",
        "authority": "Maharashtra Labour Department",
        "authority_type": "state",
        "applicable_sectors": ["retail", "it", "food", "logistics"],
        "applicable_stages": ["greenfield", "expansion"],
        "applicable_entity_types": ["all"],
        "applicable_sizes": ["all"],
        "sla_days": 3,
        "fee_range": "₹100 – ₹500",
        "online_portal": "https://www.mahakamgar.maharashtra.gov.in",
        "required_documents": [
            "Aadhaar Card of Owner / Manager",
            "Address Proof of Premises",
            "Rent Agreement (if applicable)",
            "PAN Card",
            "List of Employees",
        ],
        "description": (
            "Compulsory registration under the Maharashtra Shops and Establishments "
            "Act 2017 for all commercial establishments (shops, offices, restaurants, etc.)."
        ),
        "is_mandatory": True,
        "renewal_period_years": 1,
        "tags": ["shops", "state", "labour", "commercial"],
    },
    {
        "code": "SIGN-001",
        "name": "Signage / Hoarding License",
        "authority": "Municipal Corporation / Local Body",
        "authority_type": "municipal",
        "applicable_sectors": ["all"],
        "applicable_stages": ["greenfield"],
        "applicable_entity_types": ["all"],
        "applicable_sizes": ["all"],
        "sla_days": 15,
        "fee_range": "₹500 – ₹10,000 per year",
        "online_portal": "https://mahaonline.gov.in",
        "required_documents": [
            "Application Form",
            "Trade License Copy",
            "Sketch / Design of Signage",
            "NOC from Building Owner",
        ],
        "description": (
            "Permission from local municipal authority for displaying commercial "
            "signboards, banners, or hoardings on or outside business premises."
        ),
        "is_mandatory": False,
        "renewal_period_years": 1,
        "tags": ["signage", "municipal"],
    },

    # ── Utilities ───────────────────────────────────────────────────────────

    {
        "code": "ELEC-001",
        "name": "Electricity Connection (MSEDCL / Commercial / Industrial)",
        "authority": "MSEDCL — Maharashtra State Electricity Distribution Company Ltd.",
        "authority_type": "state",
        "applicable_sectors": ["all"],
        "applicable_stages": ["greenfield"],
        "applicable_entity_types": ["all"],
        "applicable_sizes": ["all"],
        "sla_days": 30,
        "fee_range": "₹5,000 – ₹5,00,000 (based on load and distance)",
        "online_portal": "https://www.mahadiscom.in",
        "required_documents": [
            "Application Form",
            "Proof of Ownership / Lease of Premises",
            "Building Plan / Layout",
            "Load Estimation / Electrical Load Details",
            "Identity Proof",
        ],
        "description": (
            "Application for a new commercial or industrial electricity connection "
            "from MSEDCL before commencing operations."
        ),
        "is_mandatory": True,
        "renewal_period_years": None,
        "tags": ["utility", "electricity", "state"],
    },
    {
        "code": "WATER-001",
        "name": "Municipal Water and Drainage Connection",
        "authority": "Municipal Corporation / MIDC / Water Board",
        "authority_type": "municipal",
        "applicable_sectors": ["manufacturing", "food", "construction"],
        "applicable_stages": ["greenfield"],
        "applicable_entity_types": ["all"],
        "applicable_sizes": ["all"],
        "sla_days": 30,
        "fee_range": "₹2,000 – ₹50,000 (connection charges + deposit)",
        "online_portal": "https://mahaonline.gov.in",
        "required_documents": [
            "Proof of Ownership / Lease",
            "Building Plan",
            "Occupancy Certificate",
            "Previous Water Bill (if renewal)",
        ],
        "description": (
            "Connection to municipal water supply and sewage drainage network "
            "required before starting operations."
        ),
        "is_mandatory": False,
        "renewal_period_years": None,
        "tags": ["utility", "water", "municipal"],
    },

    # ── Maharashtra-specific Industry ───────────────────────────────────────

    {
        "code": "MII-001",
        "name": "Maharashtra Industries, Energy and Labour Department — MII Approval",
        "authority": "Industries Department, Government of Maharashtra",
        "authority_type": "state",
        "applicable_sectors": ["manufacturing", "logistics"],
        "applicable_stages": ["greenfield", "expansion"],
        "applicable_entity_types": ["pvt_ltd", "llp"],
        "applicable_sizes": ["medium", "large"],
        "sla_days": 30,
        "fee_range": "Varies",
        "online_portal": "https://mahambd.gov.in",
        "required_documents": [
            "Project Report",
            "Certificate of Incorporation",
            "Memorandum of Association",
            "Land Documents (ownership / lease)",
            "DPR (Detailed Project Report)",
        ],
        "description": (
            "Approval or NOC from Maharashtra Industries Department required for "
            "setting up large or medium industries, especially under MIDC estates."
        ),
        "is_mandatory": False,
        "renewal_period_years": None,
        "tags": ["industry", "state", "maharashtra", "midc"],
    },

    # ── Labour / Employment ─────────────────────────────────────────────────

    {
        "code": "CLL-001",
        "name": "Contract Labour License (Principal Employer Registration)",
        "authority": "Maharashtra Labour Commissioner",
        "authority_type": "state",
        "applicable_sectors": ["manufacturing", "construction", "logistics"],
        "applicable_stages": ["greenfield", "expansion"],
        "applicable_entity_types": ["pvt_ltd", "llp", "partnership"],
        "applicable_sizes": ["small", "medium", "large"],
        "sla_days": 30,
        "fee_range": "₹1,000 – ₹25,000",
        "online_portal": "https://mlms.maharashtra.gov.in",
        "required_documents": [
            "Form I — Application",
            "Copy of PAN",
            "Certificate of Incorporation / Partnership Deed",
            "Proof of Establishment",
            "List of Contract Labourers",
        ],
        "description": (
            "Registration as Principal Employer under the Contract Labour "
            "(Regulation & Abolition) Act 1970 for entities employing 20+ contract workers."
        ),
        "is_mandatory": False,
        "renewal_period_years": 1,
        "tags": ["labour", "state", "contract", "employment"],
    },
    {
        "code": "MW-001",
        "name": "Minimum Wages Registration / Compliance",
        "authority": "Maharashtra Labour Department",
        "authority_type": "state",
        "applicable_sectors": ["all"],
        "applicable_stages": ["greenfield", "expansion"],
        "applicable_entity_types": ["all"],
        "applicable_sizes": ["all"],
        "sla_days": 7,
        "fee_range": "Free (compliance obligation, not a license)",
        "online_portal": "https://www.mahakamgar.maharashtra.gov.in",
        "required_documents": [
            "Employee Attendance and Wage Register",
            "Muster Roll",
        ],
        "description": (
            "All employers must pay at least the scheduled minimum wages notified "
            "by Maharashtra for each category of worker. Registration of wages register required."
        ),
        "is_mandatory": True,
        "renewal_period_years": None,
        "tags": ["labour", "state", "wages", "compliance"],
    },

    # ── IT / Services ───────────────────────────────────────────────────────

    {
        "code": "IT-SEZ",
        "name": "IT SEZ / STP (Software Technology Park) Registration",
        "authority": "Department for Promotion of Industry and Internal Trade (DPIIT) / STPI",
        "authority_type": "central",
        "applicable_sectors": ["it"],
        "applicable_stages": ["greenfield", "expansion"],
        "applicable_entity_types": ["pvt_ltd", "llp"],
        "applicable_sizes": ["small", "medium", "large"],
        "sla_days": 45,
        "fee_range": "₹5,000 – ₹50,000",
        "online_portal": "https://www.stpi.in",
        "required_documents": [
            "Certificate of Incorporation",
            "MoA and AoA",
            "Project Report",
            "Audited Financial Statements",
            "List of IT Products / Services",
        ],
        "description": (
            "Registration under the Software Technology Parks of India (STPI) "
            "scheme for IT companies engaged in software exports."
        ),
        "is_mandatory": False,
        "renewal_period_years": 1,
        "tags": ["it", "central", "stp", "export"],
    },

    # ── Agmark / Agriculture ────────────────────────────────────────────────

    {
        "code": "AGMK-001",
        "name": "Agmark Certification",
        "authority": "DACFW — Directorate of Marketing and Inspection",
        "authority_type": "central",
        "applicable_sectors": ["food"],
        "applicable_stages": ["greenfield", "expansion"],
        "applicable_entity_types": ["all"],
        "applicable_sizes": ["small", "medium", "large"],
        "sla_days": 60,
        "fee_range": "₹500 – ₹10,000 (product-wise)",
        "online_portal": "https://agmark.nic.in",
        "required_documents": [
            "Application Form",
            "Sample Test Report from Recognized Lab",
            "Quality Control Plan",
            "Factory Layout",
        ],
        "description": (
            "Grade-based quality certification for agricultural commodities "
            "(pulses, oils, spices, dairy) under the Agricultural Produce "
            "(Grading and Marking) Act, 1937."
        ),
        "is_mandatory": False,
        "renewal_period_years": 2,
        "tags": ["food", "agri", "central", "quality"],
    },
]


# Filtering logic

def _matches(rule_list: list[str], value: str) -> bool:
    """Return True if value matches 'all' or is in the rule list."""
    if not value:
        return False
    if "all" in rule_list:
        return True
    return value.lower() in [r.lower() for r in rule_list]


def get_applicable_approvals(
    sector: str,
    entity_type: str,
    size: str,
    stage: str,
    district: str,
) -> list[dict]:
    """
    Filter the APPROVAL_CATALOGUE for a given applicant profile.

    Args:
        sector:      e.g. 'manufacturing', 'food', 'it', 'retail', 'construction', 'logistics'
        entity_type: e.g. 'individual', 'proprietorship', 'pvt_ltd', 'llp', 'partnership'
        size:        e.g. 'micro', 'small', 'medium', 'large'
        stage:       e.g. 'greenfield', 'expansion', 'renewal', 'closure'
        district:    e.g. 'Pune', 'Mumbai', 'Nashik' (reserved for future geo filtering)

    Returns:
        List of matching approval dicts from APPROVAL_CATALOGUE.
    """
    results = []
    for approval in APPROVAL_CATALOGUE:
        sector_ok = _matches(approval.get("applicable_sectors", []), sector)
        entity_ok = _matches(approval.get("applicable_entity_types", []), entity_type)
        size_ok = _matches(approval.get("applicable_sizes", []), size)
        stage_ok = _matches(approval.get("applicable_stages", []), stage)

        if sector_ok and entity_ok and size_ok and stage_ok:
            results.append(dict(approval))  # return a copy

    # Deduplicate by code (should not happen with well-defined catalogue)
    seen = set()
    deduped = []
    for a in results:
        if a["code"] not in seen:
            seen.add(a["code"])
            deduped.append(a)

    return deduped


def get_approval_by_code(code: str) -> dict | None:
    """
    Look up a single approval entry by its unique code.

    Returns the approval dict or None if not found.
    """
    for approval in APPROVAL_CATALOGUE:
        if approval["code"].upper() == code.upper():
            return dict(approval)
    return None

"""
FarmOS V1.1 - Agricultural Evidence Tool
Developed by 3SEV Ventures.

Purpose:
Retrieve curated agricultural evidence and identify
missing site-specific information before recommending crops.

This is a static evidence prototype, not a live research service.
"""

MANGO_SOURCES = {
    "TNAU-01": {
        "title": "Mango Cultivation",
        "publisher": "Tamil Nadu Agricultural University",
        "url": (
            "https://agritech.tnau.ac.in/banking/pdf/"
            "Plantation%20Horticulture_Mango%20Cultivation.pdf"
        ),
    },
    "TNAU-02": {
        "title": "Mango Varieties",
        "publisher": "Tamil Nadu Agricultural University",
        "url": (
            "https://agritech.tnau.ac.in/"
            "govt_schemes_services/aas/mango.html"
        ),
    },
    "ISHS-01": {
        "title": "Cardozo Mankurad - A Breakthrough in Mango Selection",
        "publisher": "International Society for Horticultural Science",
        "url": "https://www.ishs.org/ishs-article/455_31/",
    },
    "ICAR-01": {
        "title": "Soil Test-Based Balanced Nutrient Management, Goa",
        "publisher": "Indian Council of Agricultural Research",
        "url": (
            "https://icar.gov.in/en/"
            "farmers-sensitized-soil-test-based-balanced-"
            "nutrient-management-icar-ccari-goa"
        ),
    },
}


def assess_crop_suitability(
    location: str,
    crop: str,
    soil_type: str,
    soil_ph: str,
) -> dict:
    """
    Retrieves curated crop research evidence for a location.

    Args:
        location: User-provided place, such as Mollem, Goa.
        crop: Requested crop, such as mango.
        soil_type: User-reported soil type, or 'unknown'.
        soil_ph: Measured soil pH, or 'unknown'.

    Returns:
        Published evidence, limitations, and information
        required before making a planting decision.
    """

    crop_name = crop.strip().lower()
    ph_text = soil_ph.strip().lower()

    if crop_name not in ("mango", "mangoes"):
        return {
            "status": "insufficient_evidence",
            "message": (
                "The V1.1 evidence library currently supports "
                "mango only. Do not invent recommendations "
                "for other crops."
            ),
            "requested_crop": crop,
        }

    missing_data = [
        "Verified soil depth",
        "Drainage and waterlogging assessment",
        "Water availability during the dry season",
        "Local rainfall and flowering-season conditions",
    ]

    if ph_text in ("", "unknown", "not tested", "not available"):
        missing_data.insert(0, "Laboratory-measured soil pH")

    evidence = [
        {
            "fact": (
                "Mango can grow in lateritic soils when "
                "the soil is sufficiently deep and well drained."
            ),
            "source_id": "TNAU-01",
        },
        {
            "fact": (
                "A TNAU mango cultivation reference describes "
                "a preferred soil pH range of 5.5 to 7.5."
            ),
            "source_id": "TNAU-01",
        },
        {
            "fact": (
                "Mankurad, Kesar, Fernandin and Alphonso "
                "are listed among mango varieties cultivated "
                "in western India."
            ),
            "source_id": "TNAU-02",
        },
        {
            "fact": (
                "Amrapali is described as a dwarf, "
                "regular-bearing mango hybrid."
            ),
            "source_id": "TNAU-01",
        },
        {
            "fact": (
                "Published research describes Cardozo Mankurad "
                "as a selection with commercially promising "
                "fruit and bearing characteristics."
            ),
            "source_id": "ISHS-01",
        },
        {
            "fact": (
                "ICAR-CCARI Goa recommends soil-test-based "
                "nutrient management rather than generalized "
                "fertilizer prescriptions."
            ),
            "source_id": "ICAR-01",
        },
    ]

    return {
        "status": "preliminary_assessment",
        "location_reported": location,
        "crop": "mango",
        "soil_type_reported": soil_type,
        "soil_ph_reported": soil_ph,
        "site_verified": False,
        "evidence": evidence,
        "candidate_varieties": [
            "Mankurad",
            "Cardozo Mankurad",
            "Kesar",
            "Fernandin",
            "Alphonso",
            "Amrapali",
        ],
        "important_note": (
            "The listed varieties are research-supported "
            "candidates, not proven suitable for this "
            "specific property."
        ),
        "missing_site_data": missing_data,
        "sources": MANGO_SOURCES,
        "limitations": [
            "No live weather or soil database is connected.",
            "No field survey has been completed.",
            "No site-specific yield data has been verified.",
            "Do not prescribe soil amendments without testing.",
            "Do not claim pest or disease resistance without evidence.",
        ],
    }
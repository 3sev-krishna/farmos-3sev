"""
FarmOS V1.2
Agricultural Research Source Catalogue
"""

RESEARCH_SOURCES = {

    "TNAU-01": {
        "organization": "Tamil Nadu Agricultural University",
        "title": "Mango Cultivation",
        "url": (
            "https://agritech.tnau.ac.in/banking/pdf/"
            "Plantation%20Horticulture_Mango%20Cultivation.pdf"
        ),
    },

    "TNAU-02": {
        "organization": "Tamil Nadu Agricultural University",
        "title": "Mango Varieties",
        "url": (
            "https://agritech.tnau.ac.in/"
            "govt_schemes_services/aas/mango.html"
        ),
    },

    "ISHS-01": {
        "organization": (
            "International Society for Horticultural Science"
        ),
        "title": "Cardozo Mankurad - A Breakthrough in Mango Selection",
        "url": "https://www.ishs.org/ishs-article/455_31/",
    },

    "ICAR-01": {
        "organization": "Indian Council of Agricultural Research",
        "title": "Soil Test-Based Balanced Nutrient Management, Goa",
        "url": (
            "https://icar.gov.in/en/"
            "farmers-sensitized-soil-test-based-balanced-"
            "nutrient-management-icar-ccari-goa"
        ),
    },
}


def get_research_sources() -> dict:
    """
    Return approved agricultural research source identifiers
    with their corresponding URLs.
    """
    return {
        "status": "success",
        "sources": RESEARCH_SOURCES,
    }
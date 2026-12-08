from .mock_data import HOSPITALS


def get_all_hospitals():
    return [hospital.copy() for hospital in HOSPITALS]


def get_hospital_by_id(hospital_id):
    for hospital in HOSPITALS:
        if hospital["id"] == hospital_id:
            return hospital.copy()

    return None
from enum import Enum


class CategoryEnum(str, Enum):
    mutfak = "Mutfak"
    beyaz_esya = "Beyaz Eşya"
    yatak_odasi = "Yatak Odası"
    banyo = "Banyo"
    salon = "Salon"
    elektronik = "Elektronik"
    kişisel = "Kişisel"


CATEGORIES: list[str] = [c.value for c in CategoryEnum]

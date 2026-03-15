"""
states.py — FSM holatlari (Finite State Machine).
"""

from aiogram.fsm.state import State, StatesGroup


class AddMaterial(StatesGroup):
    """Xomashyo qo'shish jarayoni."""
    waiting_name          = State()   # nom kiritish
    waiting_unit          = State()   # birlik kiritish
    waiting_current_stock = State()   # boshlang'ich miqdor
    waiting_min_stock     = State()   # minimal me'yor


class AddRecipe(StatesGroup):
    """Retsept qo'shish jarayoni."""
    waiting_input = State()   # "DoriNomi; material_id:gramm, ..." formatida


class ProduceDrug(StatesGroup):
    """Ishlab chiqarish jarayoni."""
    waiting_product_selection = State()   # inline dan dori tanlash
    waiting_quantity          = State()   # dona soni kiritish

from flask_seeder import Seeder
from models import ItemModel
from config import item_id
import logging


logging.basicConfig(format='%(asctime)s | %(levelname)s: %(message)s', level=logging.INFO)


class Item(ItemModel):
    def __init__(self, id=None, name=None):
        self.id = id
        self.name = name

items = [
    {"id": item_id.item_si, "name": "Si"},
    {"id": item_id.item_no, "name": "No"},
    {"id": item_id.item_quizas, "name": "Quizás"}
]

class ItemSeeder(Seeder):
    def __init__(self, db=None):
        super().__init__(db)
        self.priority = 1
    
    def run(self):
        for item in items:
            logging.info(f'Adding Item {item}')
            item_instance = ItemModel(**item)
            self.db.session.add(item_instance)
            self.db.session.commit()

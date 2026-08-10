from uuid import uuid4

class ItemIdSeed:
    item_si = ''
    item_no = ''
    item_quizas = ''

    def __init__(self) -> None:
        self.item_si = uuid4()
        self.item_no = uuid4()
        self.item_quizas = uuid4()

item_id = ItemIdSeed()

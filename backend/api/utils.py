from datetime import date


MONTHS = {
    1: 'января',
    2: 'февраля',
    3: 'марта',
    4: 'апреля',
    5: 'мая',
    6: 'июня',
    7: 'июля',
    8: 'августа',
    9: 'сентября',
    10: 'октября',
    11: 'ноября',
    12: 'декабря'
}

DECLENSION_MEASUREMENT_UNITS = {
    'банка': ('банка', 'банки', 'банок'),
    'батон': ('батон', 'батона', 'батонов'),
    'веточка': ('веточка', 'веточки', 'веточек'),
    'горсть': ('горсть', 'горсти', 'горстей'),
    'капля': ('капля', 'капли', 'каплей'),
    'кусок': ('кусок', 'куска', 'кусков'),
    'стакан': ('стакан', 'стакана', 'стаканов'),
    'щепотка': ('щепотка', 'щепотки', 'щепоток')
}

formatted_date = (
    f'{date.today().day} '
    f'{MONTHS[date.today().month]} '
    f'{date.today().year}'
)


def get_declension_measurement_unit(amount, unit):
    forms = DECLENSION_MEASUREMENT_UNITS.get(unit)
    if not forms:
        return unit
    if 11 <= amount % 100 <= 19:
        return forms[2]
    if amount % 10 == 1:
        return forms[0]
    elif 2 <= amount % 10 <= 4:
        return forms[1]
    return forms[2]


def get_ingredient_measurement_unit(ingredient):
    return get_declension_measurement_unit(
        ingredient['amount'],
        ingredient['ingredient__measurement_unit']
    )


def create_shopping_cart(ingredients):
    return '\n'.join([
        'Список покупок',
        f'Дата составления списка: {formatted_date}',
        '',
        'Продукты:',
        *[
            (
                f'{number}. '
                f'{ingredient["ingredient__name"].capitalize()} – '
                f'{ingredient["amount"]} '
                f'{get_ingredient_measurement_unit(ingredient)}'
            )
            for number, ingredient in enumerate(ingredients, start=1)
        ]
    ])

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

formatted_date = (
    f'{date.today().day} '
    f'{MONTHS[date.today().month]} '
    f'{date.today().year}'
)

shopping_cart_item = '{number}. {name} – {amount} {unit}'


def create_shopping_cart(ingredients):
    return '\n'.join([
        'Список покупок',
        f'Дата составления списка: {formatted_date}',
        '',
        'Продукты:',
        *[
            shopping_cart_item.format(
                number=number,
                name=ingredient['ingredient__name'].capitalize(),
                amount=ingredient['amount'],
                unit=ingredient['ingredient__measurement_unit']
                )
            for number, ingredient in enumerate(ingredients, start=1)
        ]
    ])

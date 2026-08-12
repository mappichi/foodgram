from datetime import date


def create_shopping_cart(ingredients):
    return '\n'.join(
        [
            'Список покупок',
            f'Дата составления списка: {date.today():%d.%m.%Y}',
            '',
            'Продукты:',
            *[
                (
                    f'{number}. '
                    f'{ingredient["ingredient__name"].capitalize()} – '
                    f'{ingredient["amount"]} '
                    f'{ingredient["ingredient__measurement_unit"]}'
                )
                for number, ingredient in enumerate(ingredients, start=1)
            ]
        ]
    )

import pytest
from hotel_assistant import query_parser as qp


@pytest.mark.parametrize('q,max_price,min_price', [
    ('hotel under 50 thousand in Lahore', 50000, None),
    ('hotel under 20k', 20000, None),
    ('between 20k and 50k Lahore', 50000, 20000),
    ('between 20000 and 50000', 50000, 20000),
    ('Lahore 8000', 8000, None),
    ('Lahore me 30000 se kam hotel', 30000, None),
    ('50 hazar tak Multan', 50000, None),
    ('rs 15,000 Murree', 15000, None),
    ('20000 pkr Islamabad', 20000, None),
    ('1.5 lakh Karachi', 150000, None),
    ('hello', None, None),
    ('4 star hotel in Lahore', None, None),      # "4" is stars, not money
    ('Karachi 2 km from airport', None, None),   # "2 km" is not 2k
])
def test_money(q, max_price, min_price):
    p = qp.parse(q)
    assert (p['max_price'], p['min_price']) == (max_price, min_price)


def test_city_and_stars():
    assert qp.parse('hotel in Karachi 5-star')['city'] == 'Karachi'
    assert qp.parse('hotel in Karachi 5-star')['min_rating'] == 4.5
    assert qp.parse('4 star hotel in Lahore')['min_rating'] == 3.5
    assert qp.parse('rating above 4.5 Lahore')['min_rating'] == 4.5


@pytest.mark.parametrize('q', ['hotel in Karachi', 'a nice place to park',
                               'spacious rooms'])
def test_no_bogus_ac_amenity(q):
    assert 'air_conditioning' not in qp.parse(q)['amenities']


def test_real_amenities_still_found():
    assert qp.parse('wifi and ac hotel')['amenities'] == [
        'wifi_available', 'air_conditioning']

"""Discount is 5 cents per complete dollar. Inputs are non-negative cents."""


def original(cents):
    return (cents // 100) * 5


def discount(cents):
    return round(cents / 100) * 5


def valid(cents):
    return cents >= 0

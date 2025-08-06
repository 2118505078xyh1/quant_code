from os import name


def is_leap(year):
    return (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0)


def days_in_month(year, month):
    mdays = [31, 29 if is_leap(year) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    return mdays[month - 1]


def days_from_year_start(year, month, day):
    mdays = [31, 29 if is_leap(year) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    return sum(mdays[: month - 1]) + day


# 优化：O(1) 计算到某年之前的闰年数
def leap_years_before(year):
    y = year - 1
    return y // 4 - y // 100 + y // 400


def absolute_days(y, m, d):
    return y * 365 + leap_years_before(y) + days_from_year_start(y, m, d)


def day_diff(start_str, end_str):
    y1, m1, d1 = map(int, start_str.split("-"))
    y2, m2, d2 = map(int, end_str.split("-"))
    return absolute_days(y2, m2, d2) - absolute_days(y1, m1, d1)


if __name__ == "__main__":
    # 测试
    print(day_diff("2020-12-13", "2024-12-13"))  # 4.0
    print(day_diff("2000-01-01", "2025-08-02"))  # 25.58左右

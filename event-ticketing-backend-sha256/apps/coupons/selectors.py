from apps.coupons.models import Coupon


def coupon_by_code(code, *, lock=False):
    queryset = Coupon.objects.filter(code__iexact=code.strip())
    if lock:
        queryset = queryset.select_for_update()
    return queryset.first()

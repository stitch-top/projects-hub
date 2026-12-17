"""全局分页：允许前端通过 page_size 指定每页条数，并限制最大条数。"""
from rest_framework.pagination import PageNumberPagination


class StandardPagination(PageNumberPagination):
    page_size = 50            # 默认每页条数（前端不传 page_size 时）
    page_size_query_param = 'page_size'
    max_page_size = 500       # 上限，避免一次拉取过多数据

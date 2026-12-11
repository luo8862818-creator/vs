# -*- coding: utf-8 -*-
"""API 层：gRPC channel/stub 封装。"""

from .calorie_grpc_api import CalorieGrpcApi, get_calorie_api

__all__ = ["CalorieGrpcApi", "get_calorie_api"]

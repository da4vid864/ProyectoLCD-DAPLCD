"""Análisis de ventas y clientes de un distribuidor de equipo para cocina profesional."""
from .analisis import AnalisisVentas, Analizador, PredictorRecompra, SegmentadorClientes
from .fuentes import FuenteCSV, FuenteDatos, FuenteExcel, fuente_para
from .modelos import Cliente, Pedido
from .preprocesamiento import Preprocesador
from .proyecto import ProyectoAnalisis
from .reporte import Reporte

__all__ = [
    "Analizador", "AnalisisVentas", "SegmentadorClientes", "PredictorRecompra",
    "FuenteDatos", "FuenteCSV", "FuenteExcel", "fuente_para",
    "Pedido", "Cliente", "Preprocesador", "ProyectoAnalisis", "Reporte",
]
__version__ = "1.0.0"

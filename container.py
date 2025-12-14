from dependency_injector import containers, providers
from database import db_session
from repositories import GoodsRepository, OrdersRepository
import yaml
import logging.config
import logging

def load_config(filename="config.yaml"):
    with open(filename, "r") as f:
        return yaml.safe_load(f)

def configure_logging(config):
    logging.basicConfig(
        level=config.get('logging', {}).get('level', 'INFO'),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    return logging.getLogger("AppLogger")

class Container(containers.DeclarativeContainer):
    wiring_config = containers.WiringConfiguration(modules=["main"])

    
    config_data = providers.Singleton(load_config)

    db = providers.Object(db_session)

    
    logger = providers.Singleton(configure_logging, config=config_data)

    goods_repository = providers.Factory(
        GoodsRepository,
        db_session=db,
        logger=logger,
        config=config_data
    )

    orders_repository = providers.Factory(
        OrdersRepository,
        db_session=db,
        logger=logger,
        config=config_data  
    )
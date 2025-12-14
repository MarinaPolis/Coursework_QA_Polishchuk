from flask import Flask, jsonify, request, send_from_directory
from flasgger import Swagger
from flask_cors import CORS
from pydantic import ValidationError
from flask_caching import Cache

from container import Container
from database import db_session, init_db
import schemas
from repositories import GoodsRepository, OrdersRepository


app = Flask(__name__, static_folder='static', static_url_path='')

CORS(app, resources={r"/*": {"origins": "*"}})


app.config['CACHE_TYPE'] = 'SimpleCache'
app.config['CACHE_DEFAULT_TIMEOUT'] = 60
cache = Cache(app)

# Swagger
swagger = Swagger(app, template_file="swagger.yaml")

BASE = "/api"
container = Container()

@app.before_request
def initialize_database():
    if not getattr(initialize_database, "initialized", False):
        init_db()
        initialize_database.initialized = True

@app.teardown_appcontext
def shutdown_session(exception=None):
    db_session.remove()


@app.route("/")
def serve_front():
    return send_from_directory('static', 'index.html')


@app.route(f"{BASE}/goods", methods=["GET", "POST", "DELETE", "OPTIONS"])
def goods_collection():
    repo: GoodsRepository = container.goods_repository()
    
    if request.method == "OPTIONS":
        return '', 200 

    elif request.method == "GET":
        cached_data = cache.get('all_goods')
        if cached_data:
            return jsonify(cached_data), 200 ####
            
        goods_list_orm = repo.list_goods()
        goods_list_dto = [schemas.GoodsDTO.model_validate(g) for g in goods_list_orm]
        response_data = [g.model_dump() for g in goods_list_dto]
        cache.set('all_goods', response_data)
        return jsonify(response_data), 200 ####

    elif request.method == "POST":
        try:
            data_dto = schemas.GoodsCreateDTO.model_validate(request.get_json())
        except ValidationError as e:
            return jsonify(e.errors()), 400 ####
        try:
            g_orm = repo.create_goods(data_dto)
            cache.delete('all_goods')
            return jsonify(schemas.GoodsDTO.model_validate(g_orm).model_dump()), 201 ####
        except ValueError as e:
            return jsonify({"error": str(e)}), 400  ##### 


    elif request.method == "DELETE":
        repo.delete_all_goods()
        cache.delete('all_goods')
        return '', 204 #### ppppp


@app.route(f"{BASE}/goods/<id>", methods=["GET", "PATCH", "DELETE", "OPTIONS"])
def goods_item(id: str):
    repo: GoodsRepository = container.goods_repository()

    if request.method == "OPTIONS":
        return '', 200

    g_orm = repo.get_goods(id)
    if not g_orm:
        return jsonify({"error": "Goods not found"}), 404 ####

    if request.method == "GET":
        return jsonify(schemas.GoodsDTO.model_validate(g_orm).model_dump()), 200 ####

    elif request.method == "PATCH":
        try:
            data_dto = schemas.GoodsUpdateDTO.model_validate(request.get_json())
        except ValidationError as e:
            return jsonify(e.errors()), 400 ####

        try:
            updated_orm = repo.update_goods(g_orm, data_dto)
            cache.delete('all_goods')
            return jsonify(schemas.GoodsDTO.model_validate(updated_orm).model_dump()), 200 ####
        except ValueError as e:
            return jsonify({"error": str(e)}), 400 ####
    elif request.method == "DELETE":
        if not repo.delete_goods(id):
            return jsonify({"error": "Goods not found"}), 404 ####
        cache.delete('all_goods')
        return '', 204 ####

@app.route(f"{BASE}/orders", methods=["GET", "POST", "DELETE", "OPTIONS"])
def orders_collection():
    repo: OrdersRepository = container.orders_repository()
    
    if request.method == "OPTIONS":
        return '', 200

    elif request.method == "GET":
        orders_list_orm = repo.list_orders()
        orders_list_dto = [schemas.OrderDTO.model_validate(o) for o in orders_list_orm]
        return jsonify([o.model_dump() for o in orders_list_dto]), 200 ####

    elif request.method == "POST":
        try:
            data_dto = schemas.OrderCreateDTO.model_validate(request.get_json())
        except ValidationError as e:
            return jsonify(e.errors()), 400 ####

        try:
            order_orm = repo.create_order(data_dto)
            cache.delete('all_goods')
            return jsonify(schemas.OrderDTO.model_validate(order_orm).model_dump()), 201 ####
        except ValueError as e:
            return jsonify({"error": str(e)}), 400 ####

    elif request.method == "DELETE":
        repo.delete_all_orders()
        cache.delete('all_goods')
        return '', 204


@app.route(f"{BASE}/orders/<id>", methods=["GET", "PATCH", "DELETE", "OPTIONS"])
def orders_item(id: str):
    repo: OrdersRepository = container.orders_repository()

    if request.method == "OPTIONS":
        return '', 200

    order_orm = repo.get_order(id)
    if not order_orm:
        return jsonify({"error": "Order not found"}), 404 

    if request.method == "GET":
        return jsonify(schemas.OrderDTO.model_validate(order_orm).model_dump()), 200 

    elif request.method == "PATCH":
        try:
            data_dto = schemas.OrderUpdateDTO.model_validate(request.get_json())
        except ValidationError as e:
            return jsonify(e.errors()), 400
        
        try:
            updated_orm = repo.update_order(order_orm, data_dto)
            cache.delete('all_goods')
            return jsonify(schemas.OrderDTO.model_validate(updated_orm).model_dump()), 200 ####
        except ValueError as e:
            return jsonify({"error": str(e)}), 400 ####

    elif request.method == "DELETE":
        if not repo.delete_order(id):
            return jsonify({"error": "Order not found"}), 404
        cache.delete('all_goods')
        return '', 204


if __name__ == "__main__":
    conf = container.config_data()
    app_config = conf.get('app', {})
    port = app_config.get('port', 5000)
    debug = app_config.get('debug', True)
    
    app.run(host="0.0.0.0", port=port, debug=debug)
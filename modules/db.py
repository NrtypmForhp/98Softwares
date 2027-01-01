# **********************************************
# ---------------- 98 SOFTWARES ----------------
# --------------- DATABASE MODULE --------------
# **********************************************

# ** Local databases **
from mongita import MongitaClientDisk
import os, re
from datetime import datetime
from math import ceil

# ** Server hosted databases **
from pymongo import MongoClient
from pymongo.errors import PyMongoError

# Session import
from modules.session import session

# Constants import
from modules.constants import DATABASE_DIRECTORY

# Other imports
from typing import Any

# ** Database functions **

class RemoteDatabaseError(Exception):
    """Error during operation on remote database."""

# Global database variables
_local_client: MongitaClientDisk | None = None
_local_db = None

_cached_remote_uri: str | None = None
_remote_client: MongoClient | None = None
_remote_db = None

# Function to get cached local db
def _get_local_db():
    global _local_client, _local_db

    if _local_client is None:
        local_database_file_path = os.path.join(DATABASE_DIRECTORY, "98softwares_db")
        _local_client = MongitaClientDisk(host=local_database_file_path)
        _local_db = _local_client["98softwares"]

    return _local_db

# Function to close remote client
def _close_remote_client() -> None:
    global _cached_remote_uri, _remote_client, _remote_db

    if _remote_client is not None:
        _remote_client.close()

    _cached_remote_uri = None
    _remote_client = None
    _remote_db = None

# Function to get the correct database (local or server hosted), return True if is local, False if is server hosted
def _get_current_db(force_local:bool = False, check_remote: bool = True):
    local_db = _get_local_db()

    if force_local:
        return local_db, True

    settings = session.get("settings") or {}
    db_connection = (settings.get("db_connection") or "").strip()

    if not db_connection:
        _close_remote_client()
        return local_db, True

    # If URI is changed or not exists
    if db_connection != _cached_remote_uri or _remote_client is None:
        _close_remote_client()
        client = MongoClient(db_connection, serverSelectionTimeoutMS=3000)
        try:
            if check_remote:
                client.admin.command("ping")
        except PyMongoError as exc:
            client.close()
            raise RemoteDatabaseError(
                f"Impossible to reach remote database: {exc}"
            ) from exc

        globals()["_remote_client"] = client
        globals()["_cached_remote_uri"] = db_connection
        globals()["_remote_db"] = client["98softwares"]

    return _remote_db, False

# Apply projection for local database
def _apply_projection(docs: list[dict], projection: dict) -> list[dict]:
    if not projection:
        return docs

    include_fields = {k for k, v in projection.items() if v}
    exclude_fields = {k for k, v in projection.items() if not v}

    result = []
    for doc in docs:
        if include_fields:
            filtered = {k: v for k, v in doc.items() if k in include_fields or (k == "_id" and projection.get("_id") != 0)}
        else:
            filtered = {k: v for k, v in doc.items() if k not in exclude_fields}
        result.append(filtered)
    return result

# Normalize sort for find_one function
def _normalize_sort(sort: tuple | list | None) -> list[tuple[str, int]]:
    if not sort:
        return []
    # Single case: ("_id", -1)
    if (
        isinstance(sort, tuple)
        and len(sort) == 2
        and isinstance(sort[0], str)
        and isinstance(sort[1], int)
    ):
        return [(sort[0], sort[1])]
    # List/tuple couple case: [("_id", -1), ("name", 1)]
    return [(field, direction) for field, direction in sort]

# Sanitize $setOnInsert for mongita
def _sanitize_for_mongita(update_doc: dict) -> dict:
    _MONGITA_SUPPORTED_OPS = {"$set", "$inc", "$push"}
    if not isinstance(update_doc, dict):
        return update_doc

    sanitized = {}
    for op, value in update_doc.items():
        if op == "$setOnInsert":
            # Already existing, not to be applied
            continue
        if op.startswith("$") and op not in _MONGITA_SUPPORTED_OPS:
            continue
        sanitized[op] = value
    return sanitized

# Find one from database
def find_one(collection:str, filter:dict | None = None, projection:dict | None = None, sort:tuple | None = None):
    query_filter = filter if filter is not None else {}
    query_projection = projection if projection is not None else {}
    sort_spec = _normalize_sort(sort)

    db, is_local = _get_current_db()

    if db is None:
        raise RemoteDatabaseError("Connection to remote database failed!")

    try:
        col = db[collection]
        # If it's a local database
        if is_local:
            if sort_spec:
                cursor = col.find(query_filter)
                cursor = cursor.sort(sort_spec)
                doc = next(iter(cursor.limit(1)), None)
            else:
                doc = col.find_one(query_filter)

            if doc is not None and query_projection:
                return _apply_projection([doc], query_projection)[0]
            return doc
        # If it's a server hosted database
        else:
            kwargs: dict[str, Any] = {}
            if query_projection:
                kwargs["projection"] = query_projection
            if sort_spec:
                kwargs["sort"] = sort_spec

            return col.find_one(query_filter, **kwargs)
    except PyMongoError as exc:
        if not is_local:
            raise RemoteDatabaseError(
                f"Impossible to connect to remote database: {exc}"
            ) from exc
        raise

# Find all from database
def find_all(
    collection:str,
    filter:dict | None = None,
    projection:dict | None = None,
    sort:tuple | None = None,
    skip: int | None = None,
    limit: int | None = None
):
    query_filter = filter if filter is not None else {}
    query_projection = projection if projection is not None else {}

    db, is_local = _get_current_db()

    if db is None:
        raise RemoteDatabaseError("Connection to remote database failed!")

    def _apply_pagination(cursor):
        if skip is not None and skip > 0:
            cursor = cursor.skip(skip)
        if limit is not None and limit > 0:
            cursor = cursor.limit(limit)
        return cursor

    try:
        col = db[collection]

        # If it's a local database (mongita)
        if is_local:
            cursor = col.find(query_filter)
            if sort is not None:
                cursor = cursor.sort(sort[0], sort[1])
            cursor = _apply_pagination(cursor)

            if query_projection:
                return _apply_projection(list(cursor), query_projection)
            return cursor

        # If it's a server hosted database (MongoDB)
        cursor = (
            col.find(query_filter, query_projection)
            if query_projection
            else col.find(query_filter)
        )
        if sort is not None:
            cursor = cursor.sort(sort[0], sort[1])
        return _apply_pagination(cursor)

    except PyMongoError as exc:
        if not is_local:
            raise RemoteDatabaseError(
                f"Impossible to connect to remote database: {exc}"
            ) from exc
        raise

# Insert one into database
def insert_one(collection:str, p_query:dict | None = None):
    query = p_query if p_query is not None else {}

    db, is_local = _get_current_db()

    if db is None:
        raise RemoteDatabaseError("Connection to remote database failed!")

    try:
        col = db[collection]

        col.insert_one(query)
    except PyMongoError as exc:
        if not is_local:
            raise RemoteDatabaseError(
                f"Impossible to connect to remote database: {exc}"
            ) from exc
        raise

# Update one into database
def update_one(collection:str, p_filter:dict | None = None, p_query:dict | None = None, upsert:bool = False):
    filter_doc = p_filter if p_filter is not None else {}
    update_doc = p_query if p_query is not None else {}

    db, is_local = _get_current_db()

    if db is None:
        raise RemoteDatabaseError("Connection to remote database failed!")

    try:
        col = db[collection]

        if is_local and upsert:
            if col.find_one(filter_doc) is None:
                new_doc = dict(filter_doc)
                if isinstance(update_doc, dict):
                    if isinstance(update_doc.get("$setOnInsert"), dict):
                        new_doc.update(update_doc["$setOnInsert"])
                    if isinstance(update_doc.get("$set"), dict):
                        new_doc.update(update_doc["$set"])
                    if isinstance(update_doc.get("$inc"), dict):
                        for k, v in update_doc["$inc"].items():
                            new_doc[k] = new_doc.get(k, 0) + v
                    if isinstance(update_doc.get("$push"), dict):
                        for k, v in update_doc["$push"].items():
                            existing = list(new_doc.get(k, []))
                            existing.append(v)
                            new_doc[k] = existing
                    new_doc.update(
                        {k: v for k, v in update_doc.items() if not k.startswith("$")}
                    )
                return col.insert_one(new_doc)

            safe_update = _sanitize_for_mongita(update_doc)
            return col.update_one(filter_doc, safe_update, upsert=False)

        return col.update_one(filter_doc, update_doc, upsert=upsert)
    except PyMongoError as exc:
        if not is_local:
            raise RemoteDatabaseError(
                f"Impossible to connect to remote database: {exc}"
            ) from exc
        raise

# Update many into database
def update_many(collection:str, p_filter:dict | None = None, p_query:dict | None = None, upsert:bool = False):
    filter_doc = p_filter if p_filter is not None else {}
    update_doc = p_query if p_query is not None else {}

    db, is_local = _get_current_db()

    if db is None:
        raise RemoteDatabaseError("Connection to remote database failed!")

    try:
        col = db[collection]

        if is_local and upsert:
            if col.find_one(filter_doc) is None:
                new_doc = dict(filter_doc)
                if isinstance(update_doc, dict):
                    if isinstance(update_doc.get("$setOnInsert"), dict):
                        new_doc.update(update_doc["$setOnInsert"])
                    if isinstance(update_doc.get("$set"), dict):
                        new_doc.update(update_doc["$set"])
                    if isinstance(update_doc.get("$inc"), dict):
                        for k, v in update_doc["$inc"].items():
                            new_doc[k] = new_doc.get(k, 0) + v
                    if isinstance(update_doc.get("$push"), dict):
                        for k, v in update_doc["$push"].items():
                            existing = list(new_doc.get(k, []))
                            existing.append(v)
                            new_doc[k] = existing
                    new_doc.update(
                        {k: v for k, v in update_doc.items() if not k.startswith("$")}
                    )
                return col.insert_one(new_doc)

            safe_update = _sanitize_for_mongita(update_doc)
            return col.update_many(filter_doc, safe_update, upsert=False)

        return col.update_many(filter_doc, update_doc, upsert=upsert)
    except PyMongoError as exc:
        if not is_local:
            raise RemoteDatabaseError(
                f"Impossible to connect to remote database: {exc}"
            ) from exc
        raise

# Delete one from database
def delete_one(collection:str, p_query:dict | None = None):
    query = p_query if p_query is not None else {}

    db, is_local = _get_current_db()

    if db is None:
        raise RemoteDatabaseError("Connection to remote database failed!")

    try:
        col = db[collection]

        col.delete_one(query)
    except PyMongoError as exc:
        if not is_local:
            raise RemoteDatabaseError(
                f"Impossible to connect to remote database: {exc}"
            ) from exc
        raise

# Delete many from database
def delete_many(collection:str, p_query:dict | None = None):
    query = p_query if p_query is not None else {}

    db, is_local = _get_current_db()

    if db is None:
        raise RemoteDatabaseError("Connection to remote database failed!")

    try:
        col = db[collection]

        col.delete_many(query)
    except PyMongoError as exc:
        if not is_local:
            raise RemoteDatabaseError(
                f"Impossible to connect to remote database: {exc}"
            ) from exc
        raise

# Drop collection from database
def drop_collection(collection:str):
    db, is_local = _get_current_db()

    if db is None:
        raise RemoteDatabaseError("Connection to remote database failed!")

    if collection not in db.list_collection_names():
        return

    try:
        db.drop_collection(collection)
    except PyMongoError as exc:
        if not is_local:
            raise RemoteDatabaseError(
                f"Impossible to connect to remote database: {exc}"
            ) from exc
        raise

# Function to count documents inside database
def count_documents(collection:str, p_filter:dict | None = None) -> int:
    filter_doc = p_filter if p_filter is not None else {}

    db, is_local = _get_current_db()

    if db is None:
        raise RemoteDatabaseError("Connection to remote database failed!")

    try:
        col = db[collection]

        documents = col.count_documents(filter_doc)
        return documents
    except PyMongoError as exc:
        if not is_local:
            raise RemoteDatabaseError(
                f"Impossible to connect to remote database: {exc}"
            ) from exc
        raise

# Function to ping mongodb (only for server hosted database)
def ping_mongo(db_connections_string: str, timeout_ms: int = 3000) -> bool:
    client = MongoClient(db_connections_string, serverSelectionTimeoutMS=timeout_ms)
    try:
        client.admin.command("ping")
        return True
    finally:
        client.close()

# Function to load settings (use only local database for settings)
def load_settings() -> None:
    settings_dict = {
        "language": "english",
        "style": "dark"
    }

    try:
        db, is_local = _get_current_db(True)
        if db is None:
            raise RemoteDatabaseError("Connection to remote database failed!")

        settings_collection = db["settings"]
        settings = settings_collection.find_one()

        if settings is not None:
            settings.pop("_id", None)
            settings_dict.update(settings)

    except Exception as e:
        print(f"Error on settings load: {e}")

    session.set("settings", settings_dict)

# Write settings (use only local database for settings)
def write_settings(style:str, language:str, header:str, db_connection:str, default_printer:str, default_printer_paper_width:int, default_printer_autocut:bool,
                    default_orders_printer:str, default_orders_printer_paper_width:int, default_orders_printer_autocut:bool) -> None:

    db, is_local = _get_current_db(True)

    if db is None:
        raise RemoteDatabaseError("Connection to remote database failed!")

    settings_collection = db["settings"]

    query = {
        "style": style,
        "language": language,
        "header": header,
        "db_connection": db_connection,
        "default_printer": default_printer,
        "default_printer_paper_width": default_printer_paper_width,
        "default_printer_autocut": "yes" if default_printer_autocut else "no",
        "default_orders_printer": default_orders_printer,
        "default_orders_printer_paper_width": default_orders_printer_paper_width,
        "default_orders_printer_autocut": "yes" if default_orders_printer_autocut else "no",
    }

    settings_collection.replace_one({}, query, upsert=True)

# ** Orders **

# Load categories
def load_categories() -> list[str]:
    categories = find_all("orders_products", {}, {"category": 1})
    if not categories: return []

    categories_list = []
    for item in categories:
        category_name = item.get("category")
        if category_name and category_name not in categories_list:
            categories_list.append(category_name)
    return categories_list

# Update auto order category
def update_auto_order_category(category:str, auto_order_status:str) -> None:
    update_many("orders_products", {"category": category}, {"auto_order_status": auto_order_status})

# Insert or modify product
def insert_modify_product(product_data:dict) -> None:
    filter_doc = {
        "category": product_data["category"],
        "name": product_data["name"],
    }

    existing_products = find_all("orders_products", filter_doc, {"_id": 0, "position": 1})
    existing_list = list(existing_products) if existing_products is not None else []
    existing = existing_list[0] if existing_list else None

    data_to_save = dict(product_data)

    if existing is not None and "position" in existing:
        # Existing product (preserve actual position)
        data_to_save["position"] = existing["position"]
    else:
        # New product (set new position)
        data_to_save["position"] = count_documents(
            "orders_products",
            {"category": product_data["category"]},
        )

    update_doc = {
        "$set": data_to_save,
    }
    update_one("orders_products", filter_doc, update_doc, True)

    # Update auto order category
    update_many("orders_products", {"category": product_data["category"]}, {"$set": {"auto_order_status": product_data["auto_order_category"]}})

# Load products
def load_products(category:str) -> list:
    if not category: return []

    products_loaded = find_all("orders_products", {"category": category}, {"_id": 0}, ("position", 1))

    products_list = []

    for product_item in products_loaded:
        product_dict = {
            "name": product_item["name"],
            "price": product_item["price"],
            "additions": product_item["additions"],
            "position": product_item["position"],
            "auto_order_category": product_item["auto_order_category"]
        }
        products_list.append(product_dict)

    return products_list

# Delete product
def delete_product(category:str, product_name:str) -> None:
    if not category or not product_name: return

    filter_data = {
        "category": category,
        "name": product_name
    }

    delete_one("orders_products", filter_data)

# Reorder products
def reorder_products(products_to_reorder:list[dict]) -> None:
    if not products_to_reorder: return

    for product in products_to_reorder:
        filter_doc = {
            "category": product["category"],
            "name": product ["name"]
        }
        query = {
            "$set": {
                "position": product["position"]
            }
        }
        update_one("orders_products", filter_doc, query)

# Get receipts count
def get_receipts_count() -> list[int]:
    # Get last collection
    last_receipt = find_one("orders_receipts_count", {}, {"_id": 0}, ("_id", -1))

    if last_receipt == None: # If not exists, return default receipts
        return [0, 1]

    if last_receipt["closed"] == "yes": # If last time the close button was pressed
        return [0, int(last_receipt["progressive_receipts_number"]) + 1]

    return [last_receipt["receipt_number"], last_receipt["progressive_receipts_number"]]

# Save receipt
def save_receipt(receipt_data:dict) -> None:
    insert_one("orders_receipts", receipt_data)
    update_one(
        "orders_receipts_count",
        {"progressive_receipts_number": int(receipt_data["progressive_receipts_number"])},
        {
            "$set": {
                "closed": "no",
                "receipt_number": int(receipt_data["receipt_number"]),
                "progressive_receipts_number": int(receipt_data["progressive_receipts_number"])
            },
            "$setOnInsert": {
                "first_receipt_date": receipt_data["date"],
                "first_receipt_time": receipt_data["time"],
                "first_receipt_numeric_date": int(receipt_data["numeric_date"]),
                "first_receipt_numeric_time": int(receipt_data["numeric_time"]),
                "last_receipt_date": "",
                "last_receipt_time": "",
                "last_receipt_numeric_date": 0,
                "last_receipt_numeric_time": 0
            }
        },
        True
    )

# Cash closing
def cash_closing() -> list[int]:
    receipts_count = get_receipts_count()

    # If there isn't receipts block the function
    if receipts_count[0] == 0: return receipts_count

    date_now = datetime.now()
    date = date_now.strftime("%d/%m/%Y")
    numeric_date = int(date_now.strftime("%Y%m%d"))
    time = date_now.strftime("%H:%M:%S")
    numeric_time = int(f"1{date_now.strftime('%H%M%S')}")

    update_one(
        "orders_receipts_count",
        {"progressive_receipts_number": receipts_count[1]},
        {
            "$set": {
                "closed": "yes",
                "receipt_number": receipts_count[0],
                "progressive_receipts_number": receipts_count[1],
                "last_receipt_date": date,
                "last_receipt_time": time,
                "last_receipt_numeric_date": numeric_date,
                "last_receipt_numeric_time": numeric_time
            }
        }
    )
    return [0, receipts_count[1] + 1]

# Get total shift
def get_total_shift() -> dict:
    receipts_count = get_receipts_count()

    if receipts_count[0] == 0:
        return {
            "grand_total": 0.0,
            "receipt_number": receipts_count[0],
            "progressive_receipts_number": receipts_count[1]
        }

    receipts = find_all("orders_receipts", {"progressive_receipts_number": receipts_count[1]}, {"_id": 0, "grand_total": 1})

    grand_total = 0.0
    for receipt in receipts:
        grand_total += float(receipt["grand_total"])

    return {
        "grand_total": grand_total,
        "receipt_number": receipts_count[0],
        "progressive_receipts_number": receipts_count[1]
    }

# Get receipt data for management
def get_receipts_data_for_management(receipt_number:str) -> dict:
    # Check receipt number
    normalized_receipt_number = receipt_number.replace(" ", "")
    receipt_number_list = normalized_receipt_number.split("/")

    if len(receipt_number_list) != 2: return {}

    try:
        receipt = int(receipt_number_list[0])
        progressive_receipt_number = int(receipt_number_list[1])
    except ValueError: return {}

    # Get receipt
    receipt_data = find_one("orders_receipts", {"receipt_number": receipt, "progressive_receipts_number": progressive_receipt_number})

    if receipt_data == None: return {}

    return dict(receipt_data)

# ** Orders Database **

# Function for $regex working on local database
def _matches_receipt_tokens(receipt: dict, tokens: list[str]) -> bool:
    if not tokens:
        return True

    customer = str(receipt.get("customer") or "").lower()
    products = receipt.get("products") or []

    for token in tokens:
        needle = token.lower()
        in_customer = needle in customer

        in_products = False
        in_additions = False
        for product in products:
            if not isinstance(product, dict):
                continue
            prod_name = str(product.get("product") or "").lower()
            if needle in prod_name:
                in_products = True
                break
            for addition in product.get("additions") or []:
                if isinstance(addition, dict):
                    add_name = str(addition.get("addition") or "").lower()
                    if needle in add_name:
                        in_additions = True
                        break
            if in_additions:
                break

        if not (in_customer or in_products or in_additions):
            return False

    return True

def get_receipts_for_orders_database(start_day:int, end_day:int, start_time:int, end_time:int, receipts_filter:str = "", receipts_page:int = 1) -> dict:
    max_receipts = 10 # Define how many receipts load from database
    receipts = {
        "total_pages": 1,
        "receipts_info": {},
        "receipts_list": []
    }

    _, is_local = _get_current_db()

    base_filter: dict[str, Any] = {
        "numeric_date": {"$gte": start_day, "$lte": end_day},
        "numeric_time": {"$gte": start_time, "$lte": end_time},
    }

    tokens = [t.strip() for t in receipts_filter.split() if t.strip()]
    db_filter: dict[str, Any] = dict(base_filter)

    if tokens and not is_local:
        word_clauses = []
        for token in tokens:
            pattern = {"$regex": re.escape(token), "$options": "i"}
            word_clauses.append({
                "$or": [
                    {"customer": pattern},
                    {"products.product": pattern},
                    {"products.additions.addition": pattern},
                ]
            })
        db_filter["$and"] = word_clauses

    projection = {
        "_id": 0,
        "numeric_date": 0,
        "numeric_time": 0
    }

    if is_local and tokens:
        local_projection = {
            "_id": 0,
            "numeric_date": 0,
            "numeric_time": 0,
        }
        all_in_range = list(find_all("orders_receipts", base_filter, local_projection))
        filtered_docs = [r for r in all_in_range if _matches_receipt_tokens(r, tokens)]

        total_documents = len(filtered_docs)
        if total_documents == 0:
            return receipts

        total_pages = ceil(total_documents / max_receipts)
        if receipts_page > total_pages:
            receipts_page = total_pages
        collections_to_skip = (receipts_page * max_receipts) - max_receipts

        db_receipts_list = filtered_docs[collections_to_skip : collections_to_skip + max_receipts]
        db_receipts = filtered_docs
    else:
        # Count documents
        total_documents = count_documents("orders_receipts", db_filter)
        if total_documents == 0: return receipts

        # Get total pages and set limits and skip
        total_pages = ceil(total_documents / max_receipts)
        if receipts_page > total_pages: receipts_page = total_pages
        collections_to_skip = (receipts_page * max_receipts) - max_receipts

        db_receipts_list = list(find_all("orders_receipts", db_filter, projection, skip=collections_to_skip, limit=max_receipts))

    receipts_list = []

    for receipt in db_receipts_list:
        customer_and_table = ""
        if receipt["customer"]:
            customer_and_table += receipt["customer"]
        if receipt["table"] != -1:
            if receipt["customer"]: customer_and_table += " - "
            customer_and_table += f"{session.get('msg')['orders_view']['customer-table-number']}: {receipt['table']}"

        receipt_dict = {
            "number": f"{receipt['receipt_number']}/{receipt['progressive_receipts_number']}",
            "date_and_time": f"{receipt['date']} - {receipt['time']}",
            "customer_and_table": customer_and_table,
            "products_count": len(receipt["products"]),
            "grand_total": f"{receipt['grand_total']:.2f}"
        }
        receipts_list.append(receipt_dict)

    # Get receipts info
    receipts_info_projection = {
        "_id": 0,
        "products": 1,
        "grand_total": 1
    }
    db_receipts = find_all("orders_receipts", db_filter, receipts_info_projection)
    grand_total = 0.0
    products_total = {}

    for receipt in db_receipts:
        grand_total += float(receipt.get("grand_total", 0.0))
        for product in receipt.get("products", []):
            name = product["product"]
            qty = product.get("quantity", 0)
            total = float(product.get("total_price", 0.0))

            entry = products_total.setdefault(
                name,
                {"product": name, "quantity": 0, "grand_total": 0.0},
            )
            entry["quantity"] += qty
            entry["grand_total"] += total

    products_total_sorted = sorted(
        products_total.values(),
        key=lambda row: float(row["grand_total"]),
        reverse=True,
    )

    average_revenue = grand_total / total_documents

    receipts = {
        "total_pages": total_pages,
        "grand_total": grand_total,
        "receipts_info": {
            "receipts_count": total_documents,
            "grand_total": grand_total,
            "average_revenue": average_revenue,
            "products_total": products_total_sorted
        },
        "receipts_list": receipts_list
    }

    return receipts

# Delete receipt
def delete_receipt(receipt_complete_number:str) -> None:
    receipt_complete_number_list = receipt_complete_number.split("/")

    # Check integrity
    if len(receipt_complete_number_list) != 2: return
    try:
        receipt_number = int(receipt_complete_number_list[0])
        progressive_receipts_number = int(receipt_complete_number_list[1])
    except ValueError: return

    query = {
        "receipt_number": receipt_number,
        "progressive_receipts_number": progressive_receipts_number
    }
    delete_one("orders_receipts", query)

# Delete all searched receipts
def delete_searched_receipts(start_day:int, end_day:int, start_time:int, end_time:int, receipts_filter:str = "") -> None:
    _, is_local = _get_current_db()

    base_filter: dict[str, Any] = {
        "numeric_date": {"$gte": start_day, "$lte": end_day},
        "numeric_time": {"$gte": start_time, "$lte": end_time},
    }

    tokens = [t.strip() for t in receipts_filter.split() if t.strip()]

    if not tokens:
        delete_many("orders_receipts", base_filter)
        return

    if not is_local:
        db_filter: dict[str, Any] = dict(base_filter)
        word_clauses = []
        for token in tokens:
            pattern = {"$regex": re.escape(token), "$options": "i"}
            word_clauses.append({
                "$or": [
                    {"customer": pattern},
                    {"products.product": pattern},
                    {"products.additions.addition": pattern},
                ]
            })
        db_filter["$and"] = word_clauses
        delete_many("orders_receipts", db_filter)
        return

    projection = {"_id": 1, "customer": 1, "products": 1}
    candidates = list(find_all("orders_receipts", base_filter, projection))
    ids_to_delete = [
        doc["_id"]
        for doc in candidates
        if "_id" in doc and _matches_receipt_tokens(doc, tokens)
    ]

    if not ids_to_delete:
        return

    try:
        delete_many("orders_receipts", {"_id": {"$in": ids_to_delete}})
    except Exception:
        # Fallback difensivo se la versione di Mongita non gestisce $in in delete_many
        for doc_id in ids_to_delete:
            delete_one("orders_receipts", {"_id": doc_id})

# Reset receipts database
def reset_receipts_database() -> None:
    drop_collection("orders_receipts")
    drop_collection("orders_receipts_count")

from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from sqlmodel import Field, Relationship, SQLModel, select

from app.database import SessionDep, engine
from app.register import Menedger, User, get_current_user, reg


class ProductBase(SQLModel):
    productname: str = Field(index=True)
    price: int


class Product(ProductBase, table=True):
    id: int | None = Field(default=None, primary_key=True)

    orders: list["Order"] = Relationship(back_populates="product")


class ProductUpdate(SQLModel):
    productname: str | None = None
    price: int | None = None


class OrderBase(SQLModel):
    order: bool
    quantity: int = 1


class Order(OrderBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    username: str = Field(index=True)

    product_id: int = Field(foreign_key="product.id")
    product: Product = Relationship(back_populates="orders")


class OrderUpdate(SQLModel):
    order: bool
    productname: str
    quantity: int = 1


def create_db():
    SQLModel.metadata.create_all(engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db()
    yield


app = FastAPI(lifespan=lifespan)

app.include_router(reg)


@app.get("/products")
def product(
    user: Annotated[User, Depends(get_current_user)],
    session: SessionDep,
    offset: int = 0,
    limit: Annotated[int, Query(le=100)] = 100,
):
    products = session.exec(select(Product).offset(offset).limit(limit)).all()
    return products


@app.get("/products/cost")
def product_cost(
    user: Annotated[User, Depends(get_current_user)],
    session: SessionDep,
):
    statement = select(Order).where(Order.username == user.username)
    user_orders = session.exec(statement).all()

    if not user_orders:
        return {"message": "You don't have products", "Total cost": 0}

    total_sum = 0

    for order in user_orders:
        item = order.product.price * order.quantity
        total_sum += item
    return {"Total cost": total_sum}


@app.post("/products")
def add_product(
    product: ProductBase,
    menedger: Annotated[Menedger, Depends(get_current_user)],
    session: SessionDep,
):
    if not menedger.menedger:
        raise HTTPException(status_code=403, detail="Permission denied")
    item = session.exec(
        select(Product).where(Product.productname == product.productname)
    ).all()
    if item:
        raise HTTPException(status_code=403, detail="The product is already available")
    db_product = Product.model_validate(product)
    session.add(db_product)
    session.commit()
    session.refresh(db_product)
    return db_product


@app.delete("/products/{productname}")
def delete_product(
    productname: str,
    menedger: Annotated[Menedger, Depends(get_current_user)],
    session: SessionDep,
):
    if not menedger.menedger:
        raise HTTPException(status_code=403, detail="Permission denied")
    product = session.exec(
        select(Product).where(Product.productname == productname)
    ).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    session.delete(product)
    session.commit()
    return {"Product delete": True}


@app.patch("/products/{productname}")
def patch_product(
    productname: str,
    product: ProductUpdate,
    menedger: Annotated[Menedger, Depends(get_current_user)],
    session: SessionDep,
):
    if not menedger.menedger:
        raise HTTPException(status_code=403, detail="Permission denied")
    product_db = session.exec(
        select(Product).where(Product.productname == productname)
    ).first()
    if not product_db:
        raise HTTPException(status_code=404, detail="Product not found")
    product_data = product.model_dump(exclude_unset=True)
    product_db.sqlmodel_update(product_data)
    session.add(product_db)
    session.commit()
    session.refresh(product_db)
    return product_db


@app.post("/products/order")
def product_order(
    order: OrderUpdate,
    user: Annotated[User, Depends(get_current_user)],
    session: SessionDep,
):
    data = session.exec(
        select(Order)
        .join(Product)
        .where(
            Order.username == user.username,
            Product.productname == order.productname,
        )
    ).first()
    if data:
        data.quantity = data.quantity + order.quantity
        session.add(data)
        session.commit()
        return {"You order add": order.quantity}
    product = session.exec(
        select(Product).where(Product.productname == order.productname)
    ).first()

    if not product or not product.id:
        return {"error": "Product not found"}

    db_order = Order(
        **order.model_dump(), username=user.username, product_id=product.id
    )
    session.add(db_order)
    session.commit()
    session.refresh(db_order)
    return db_order


@app.get("/my_orders")
def my_orders(user: Annotated[User, Depends(get_current_user)], session: SessionDep):

    data = session.exec(select(Order).where(Order.username == user.username)).all()
    if not data:
        return {"message": "You don't have products", "Total cost": 0}

    total_sum = 0

    for order in data:
        item = order.product.price * order.quantity
        total_sum += item
    return {"You products": data, "Total cost": total_sum}

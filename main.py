from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, create_engine
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import sessionmaker, relationship, Session
from passlib.context import CryptContext
from pydantic import ConfigDict
from datetime import datetime, timedelta
import pytz
import jwt

# -------------------- CONFIG --------------------
DATABASE_URL = "sqlite:///./fitness.db"
SECRET_KEY = "supersecretkey"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60
IST = pytz.timezone("Asia/Kolkata")

# -------------------- DATABASE SETUP --------------------
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# -------------------- MODELS --------------------
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    bookings = relationship("Booking", back_populates="user")

class FitnessClass(Base):
    __tablename__ = "classes"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    date_time = Column(DateTime, nullable=False)
    instructor = Column(String, nullable=False)
    available_slots = Column(Integer, nullable=False)
    bookings = relationship("Booking", back_populates="fitness_class")

class Booking(Base):
    __tablename__ = "bookings"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    class_id = Column(Integer, ForeignKey("classes.id"))
    client_name = Column(String, nullable=False)
    client_email = Column(String, nullable=False)

    user = relationship("User", back_populates="bookings")
    fitness_class = relationship("FitnessClass", back_populates="bookings")

Base.metadata.create_all(bind=engine)

# -------------------- AUTH SETUP --------------------
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")

# -------------------- SCHEMAS --------------------
class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class ClassCreate(BaseModel):
    name: str
    dateTime: datetime = Field(..., alias="dateTime")
    instructor: str
    availableSlots: int = Field(..., alias="availableSlots")


class ClassResponse(BaseModel):
    id: int
    name: str
    dateTime: datetime
    instructor: str
    availableSlots: int

    model_config = ConfigDict(from_attributes=True)

class BookingCreate(BaseModel):
    class_id: int
    client_name: str
    client_email: EmailStr

class BookingResponse(BaseModel):
    id: int
    class_id: int
    client_name: str
    client_email: str
    class_name: str
    class_time: datetime

    model_config = ConfigDict(from_attributes=True)

# -------------------- UTILS --------------------
def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=15))
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

# -------------------- DEPENDENCIES --------------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except jwt.PyJWTError:
        raise credentials_exception

    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise credentials_exception
    return user

# -------------------- APP INIT --------------------
app = FastAPI(title="Fitness Studio Booking API")

# -------------------- AUTH ROUTES --------------------
@app.post("/signup", response_model=dict)
def signup(user: UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.email == user.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    new_user = User(
        name=user.name,
        email=user.email,
        hashed_password=get_password_hash(user.password)
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {"message": "User registered successfully"}


@app.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Invalid email or password")

    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

# -------------------- CLASS ROUTES --------------------
@app.post("/classes", response_model=ClassResponse)
def create_class(
    class_data: ClassCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Convert incoming datetime to IST
    ist_time = class_data.dateTime.astimezone(IST)

    new_class = FitnessClass(
        name=class_data.name,
        date_time=ist_time,
        instructor=class_data.instructor,
        available_slots=class_data.availableSlots
    )
    db.add(new_class)
    db.commit()
    db.refresh(new_class)

    return ClassResponse(
        id=new_class.id,
        name=new_class.name,
        dateTime=new_class.date_time,
        instructor=new_class.instructor,
        availableSlots=new_class.available_slots
    )


@app.get("/classes", response_model=list[ClassResponse])
def get_classes(db: Session = Depends(get_db)):
    now_ist = datetime.now(IST)
    classes = db.query(FitnessClass).filter(FitnessClass.date_time >= now_ist).all()

    return [
        ClassResponse(
            id=c.id,
            name=c.name,
            dateTime=c.date_time,
            instructor=c.instructor,
            availableSlots=c.available_slots
        )
        for c in classes
    ]

# -------------------- BOOKING ROUTES --------------------
@app.post("/book", response_model=dict)
def book_class(
    booking_data: BookingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    fitness_class = db.query(FitnessClass).filter(FitnessClass.id == booking_data.class_id).first()

    if not fitness_class:
        raise HTTPException(status_code=404, detail="Class not found")

    if fitness_class.available_slots <= 0:
        raise HTTPException(status_code=400, detail="No available slots")

    # Prevent duplicate booking by same user
    existing_booking = db.query(Booking).filter(
        Booking.user_id == current_user.id,
        Booking.class_id == booking_data.class_id
    ).first()
    if existing_booking:
        raise HTTPException(status_code=400, detail="You have already booked this class")

    new_booking = Booking(
        user_id=current_user.id,
        class_id=fitness_class.id,
        client_name=booking_data.client_name,
        client_email=booking_data.client_email
    )

    fitness_class.available_slots -= 1

    db.add(new_booking)
    db.commit()
    db.refresh(new_booking)

    return {"message": "Booking successful"}


@app.get("/bookings", response_model=list[BookingResponse])
def get_user_bookings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    bookings = db.query(Booking).filter(Booking.user_id == current_user.id).all()

    response = []
    for booking in bookings:
        response.append(BookingResponse(
            id=booking.id,
            class_id=booking.class_id,
            client_name=booking.client_name,
            client_email=booking.client_email,
            class_name=booking.fitness_class.name,
            class_time=booking.fitness_class.date_time
        ))

    return response

# -------------------- ROOT --------------------
@app.get("/")
def root():
    return {"message": "Fitness Studio Booking API is running"}

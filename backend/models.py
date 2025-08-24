from sqlalchemy import Column, Integer, String, Float, Text, Boolean, ForeignKey, DateTime, UniqueConstraint
from sqlalchemy.orm import declarative_base, relationship
import datetime

Base = declarative_base()

class User(Base):
    __tablename__ = "Users"
    
    UserID = Column(Integer, primary_key=True)
    Username = Column(String, nullable=False)
    Email = Column(String, nullable=False, unique=True)
    PasswordHash = Column(String, nullable=False)
    Age = Column(Integer)
    Gender = Column(String)
    PhoneNumber = Column(String)
    CreatedAt = Column(DateTime, default=datetime.datetime.utcnow)
    ModifiedBy = Column(String)
    UserRole = Column(String)

    # Relationships
    created_locations = relationship("Location", foreign_keys='Location.CreatedBy', back_populates="creator")
    modified_locations = relationship("Location", foreign_keys='Location.ModifiedBy', back_populates="modifier")
    created_reviews = relationship("Review", foreign_keys='Review.CreatedBy', back_populates="creator")
    approved_reviews = relationship("Review", foreign_keys='Review.ApprovedBy', back_populates="approver")

class Location(Base):
    __tablename__ = "Locations"

    LocationID = Column(Integer, primary_key=True)
    Longitude = Column(Float)
    Latitude = Column(Float)
    Suburb = Column(String)
    PostCode = Column(Integer)
    StreetName = Column(String)
    StreetNumber = Column(String)
    LocationName = Column(String)
    CreatedAt = Column(DateTime, default=datetime.datetime.utcnow)
    ModifiedAt = Column(DateTime)
    CreatedBy = Column(Integer, ForeignKey("Users.UserID"))
    ModifiedBy = Column(Integer, ForeignKey("Users.UserID"))

    # Relationships
    reviews = relationship("Review", back_populates="location")
    creator = relationship("User", foreign_keys=[CreatedBy], back_populates="created_locations")
    modifier = relationship("User", foreign_keys=[ModifiedBy], back_populates="modified_locations")

class Review(Base):
    __tablename__ = "Reviews"

    ReviewID = Column(Integer, primary_key=True)
    LocationID = Column(Integer, ForeignKey("Locations.LocationID"), nullable=False)
    UserID = Column(Integer, ForeignKey("Users.UserID"), nullable=True)
    Comment = Column(Text)
    Rating = Column(Integer)
    Approved = Column(Boolean, default=False)
    ApprovedBy = Column(Integer, ForeignKey("Users.UserID"))
    CreatedAt = Column(DateTime, default=datetime.datetime.utcnow)
    ModifiedAt = Column(DateTime)
    CreatedBy = Column(Integer, ForeignKey("Users.UserID"))
    ModifiedBy = Column(Integer, ForeignKey("Users.UserID"))

    # Relationships
    location = relationship("Location", back_populates="reviews")
    creator = relationship("User", foreign_keys=[CreatedBy], back_populates="created_reviews")
    approver = relationship("User", foreign_keys=[ApprovedBy], back_populates="approved_reviews")
    images = relationship("Image", back_populates="review")
    replies = relationship(
        "Reply",
        foreign_keys="[Reply.ParentReviewID]",
        back_populates="parent_review",
        cascade="all, delete-orphan"
    )

class Image(Base):
    __tablename__ = "ImageTable"

    ImageID = Column(Integer, primary_key=True)
    ReviewID = Column(Integer, ForeignKey("Reviews.ReviewID"), nullable=False)

    # Relationship
    review = relationship("Review", back_populates="images")

class Reply(Base):
    __tablename__ = "Replies"

    ParentReviewID = Column(Integer, ForeignKey("Reviews.ReviewID"), primary_key=True)
    ChildReviewID = Column(Integer, ForeignKey("Reviews.ReviewID"), primary_key=True)

    # Relationships
    parent_review = relationship("Review", foreign_keys=[ParentReviewID], back_populates="replies")
    child_review = relationship("Review", foreign_keys=[ChildReviewID])

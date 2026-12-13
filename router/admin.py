from models import Users,Companies,CompanyMembers,CandidateProfile,CandidateSkills
from router.auth import get_current_user,get_db
from fastapi import APIRouter,Depends,HTTPException
from typing import Annotated
from sqlalchemy.orm import Session
import math
from fastapi.responses import JSONResponse


router = APIRouter(prefix="",tags=["Admin Control"])

db_dependency = Annotated[Session,Depends(get_db)]
user_dependency = Annotated[dict,Depends(get_current_user)]


# user part 

@router.get("/all-user/{page}/{limit}")
def all_User(db:db_dependency,user:user_dependency,page:int=1,limit:int=10):
   
    if user.get("role") !='admin':
        raise HTTPException(status_code=413,detail="Unauthenticated")
    offest = (page-1)*limit
    retriveuser = db.query(Users).limit(limit).offset(offest).all()
    total_user = db.query(Users).count()
    return {
        'total_user': total_user,
        'page':page,
        'total_page':math.ceil(total_user/limit),
        'users':retriveuser
    }
@router.get("/active-user-list/{page}/{limit}")
def active_user_list(db:db_dependency,user:user_dependency,page:int=1,limit:int=10):
    if user.get("role") !='admin':
        raise HTTPException(status_code=413,detail="Unauthenticated")
    offest = (page-1)*limit
    retriveuser = db.query(Users).filter(Users.is_active==True).limit(limit).offset(offest).all()
    total_user_active = db.query(Users).filter(Users.is_active==True).count()
    return {
        'total_user_active': total_user_active,
        'page':page,
        'total_page':math.ceil(total_user_active/limit),
        'users':retriveuser
    }
@router.get("/deactive-user-list/{page}/{limit}")
def deactive_user_list(db:db_dependency,user:user_dependency,page:int=1,limit:int=10):
    if user.get("role") !='admin':
        raise HTTPException(status_code=413,detail="Unauthenticated")
    offest = (page-1)*limit
    retriveuser = db.query(Users).filter(Users.is_active==False).limit(limit).offset(offest).all()
    total_user_deactive = db.query(Users).filter(Users.is_active==False).count()
    return {
        'total_user_deactive': total_user_deactive,
        'page':page,
        'total_page':math.ceil(total_user_deactive/limit),
        'users':retriveuser
    }

@router.get("/unverify-user-list/{page}/{limit}")
def veryfy_user_list(db:db_dependency,user:user_dependency,page:int=1,limit:int=10):
    if user.get("role") !='admin':
        raise HTTPException(status_code=413,detail="Unauthenticated")
    offest = (page-1)*limit
    retriveuser = db.query(Users).filter(Users.is_verified==False).limit(limit).offset(offest).all()
    total_unveryfy_user = db.query(Users).filter(Users.is_verified==False).count()
    return {
        'total_unveryfy_user': total_unveryfy_user,
        'page':page,
        'total_page':math.ceil(total_unveryfy_user/limit),
        'users':retriveuser
    }

@router.get("/verify-user-list/{page}/{limit}")
def veryfy_user_list(db:db_dependency,user:user_dependency,page:int=1,limit:int=10):
    if user.get("role") !='admin':
        raise HTTPException(status_code=413,detail="Unauthenticated")
    offest = (page-1)*limit
    retriveuser = db.query(Users).filter(Users.is_verified==True).limit(limit).offset(offest).all()
    total_veryfy_user = db.query(Users).filter(Users.is_verified==True).count()
    return {
        'total_user_verify': total_veryfy_user,
        'page':page,
        'total_page':math.ceil(total_veryfy_user/limit),
        'users':retriveuser
    }

@router.put("/deactive-user/{user_id}")
def deactive_user(db:db_dependency,user:user_dependency,user_id:int):
    if user.get('role') != 'admin':
            raise HTTPException(status_code=413,detail="Unauthorize access")
    
    da_user = db.query(Users).filter(Users.id == user_id).first()
    if da_user is None:
        raise HTTPException(status_code=401,detail="User Not Found")
    if da_user.is_active:
        raise HTTPException(status_code=402,detail="User Already Deactivate")
    da_user.is_active =False
    db.commit()
    db.refresh()
    return JSONResponse(status_code=201,content={"message":f"{da_user.username} successfully deactivate"})

@router.put("/active-user/{user_id}")
def active_user(db:db_dependency,user:user_dependency,user_id:int):
    if user.get('role') != 'admin':
            raise HTTPException(status_code=413,detail="Unauthorize access")
    
    ac_user = db.query(Users).filter(Users.id == user_id).first()
    if ac_user is None:
        raise HTTPException(status_code=401,detail="User Not Found")
    if ac_user.is_active==True:
        raise HTTPException(status_code=402,detail="User Already activate")
    ac_user.is_active =False
    db.commit()
    db.refresh()
    return JSONResponse(status_code=201,content={"message":f"{ac_user.username} successfully activate"})


# Company part 

@router.get("all-company/{page}/{limit}")
def all_company(db:db_dependency,user:user_dependency,page:int=1,limit:int=10):
    if user.get('role') != 'admin':
            raise HTTPException(status_code=413,detail="Unauthorize access")
    offset = (page-1)*limit
    companies = db.query(Companies).offset(offset).limit(limit).all()
    total_company = db.query(Companies).all().count()
    return{
         "total-page":math.ceil(total_company/limit),
         "page":page,
         "limit":limit,
         "total-company":total_company,
         "result":companies
    }

@router.get("approve-company/{page}/{limit}")
def approve_company(db:db_dependency,user:user_dependency,page:int=1,limit:int=10):
    if user.get('role') != 'admin':
            raise HTTPException(status_code=413,detail="Unauthorize access")
    offset = (page-1)*limit
    companies = db.query(Companies).filter(Companies.is_approved==True).offset(offset).limit(limit).all()
    total_company = db.query(Companies).filter(Companies.is_approved ==True).all().count()
    return{
         "total-page":math.ceil(total_company/limit),
         "page":page,
         "limit":limit,
         "total-company":total_company,
         "result":companies
    }

@router.get("unapprove-company/{page}/{limit}")
def unapprove_company(db:db_dependency,user:user_dependency,page:int=1,limit:int=10):
    if user.get('role') != 'admin':
            raise HTTPException(status_code=413,detail="Unauthorize access")
    offset = (page-1)*limit
    companies = db.query(Companies).filter(Companies.is_approved==False).offset(offset).limit(limit).all()
    total_company = db.query(Companies).filter(Companies.is_approved ==False).all().count()
    return{
         "total-page":math.ceil(total_company/limit),
         "page":page,
         "limit":limit,
         "total-company":total_company,
         "result":companies
    }


@router.put("/approve-company/{cmp_id}")
def approve_company(db:db_dependency,user:user_dependency,cmp_id:int):
     if user.get('role') != 'admin':
        raise HTTPException(status_code=413,detail="Unauthorize access")
     company = db.query(Companies).filter(Companies.id ==cmp_id).first()
     if company is None:
          raise HTTPException(status_code=404,detail="Company Not Found")
     if company.is_approved:
          raise HTTPException(status_code=401,detail="Company alrady approve")
     company.is_approved =True
     db.commit()
     db.refresh()
     return JSONResponse(status_code=201,content={'message':f"{company.name} is Approve"})

@router.put("/disapprove-company/{cmp_id}")
def disapprove_company(db:db_dependency,user:user_dependency,cmp_id:int):
     if user.get('role') != 'admin':
        raise HTTPException(status_code=413,detail="Unauthorize access")
     company = db.query(Companies).filter(Companies.id ==cmp_id).first()
     if company is None:
          raise HTTPException(status_code=404,detail="Company Not Found")
     if company.is_approved==False:
             raise HTTPException(status_code=401,detail="Company alrady disapprove")
     company.is_approved =True
     db.commit()
     db.refresh()
     return JSONResponse(status_code=201,content={'message':f"{company.name} is disapprove"})
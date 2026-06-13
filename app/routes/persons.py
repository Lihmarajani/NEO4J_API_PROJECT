from fastapi import APIRouter, Body, HTTPException
from app.database import driver  
from typing import List, Optional

router = APIRouter()


# ---------------- READ NODES ----------------
@router.get("/persons")
def get_persons():
    """Return all persons and their friends"""
    try:
        with driver.session() as session:
            result = session.run("""
            MATCH (p:Person)
            OPTIONAL MATCH (p)-[:FRIEND]->(f)
            RETURN p.name AS person, f.name AS friend
            """)
            return [
                {"person": r["person"], "friend": r["friend"]}
                for r in result
            ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------------- ADD NODE ----------------
@router.post("/add_person")
def add_person(
    name: str = Body(..., embed=True),
    friends_with: Optional[List[str]] = Body(None, embed=True)
):
    """Add a new person and optionally connect to multiple friends"""
    try:
        with driver.session() as session:
            session.run("MERGE (p:Person {name: $name})", name=name)
            if friends_with:
                for friend in friends_with:
                    session.run("""
                    MATCH (p:Person {name: $name})
                    MATCH (f:Person {name: $friend})
                    MERGE (p)-[:FRIEND]->(f)
                    """, name=name, friend=friend)
        return {"message": f"Person '{name}' added successfully!"}
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------------- UPDATE NODE ----------------
@router.put("/update_person")
def update_person(
    old_name: str = Body(..., embed=True),
    new_name: str = Body(..., embed=True),
    friends_with: Optional[List[str]] = Body(None, embed=True)
):
    """Update a person's name and optionally update friends"""
    try:
        with driver.session() as session:
            # Rename node and verify existence
            rec = session.run(
                "MATCH (p:Person {name: $old}) SET p.name = $new RETURN COUNT(p) AS updated",
                old=old_name,
                new=new_name
            ).single()
            if not rec or rec["updated"] == 0:
                raise HTTPException(status_code=404, detail="Person not found")

            if friends_with is not None:
                # Remove existing FRIEND relationships from this person
                session.run(
                    "MATCH (p:Person {name: $name})-[r:FRIEND]->() DELETE r",
                    name=new_name
                )
                # Recreate based on provided list (empty list => none)
                for friend in friends_with:
                    session.run("""
                    MATCH (p:Person {name: $name})
                    MATCH (f:Person {name: $friend})
                    MERGE (p)-[:FRIEND]->(f)
                    """, name=new_name, friend=friend)
        message = f"Person '{old_name}' updated to '{new_name}' successfully!"
        return {"message": message}
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------------- DELETE NODE ----------------
@router.delete("/delete_person")
def delete_person(name: str = Body(..., embed=True)):
    try:
        with driver.session() as session:
            result = session.run("""
            MATCH (p:Person {name: $name})
            WITH p, COUNT(p) AS c
            DETACH DELETE p
            RETURN c AS deleted
            """, name=name)

            record = result.single()

            if record["deleted"] == 0:
                raise HTTPException(status_code=404, detail="Person not found")

        return {"message": f"Person '{name}' deleted successfully!"}

    except HTTPException as he:
       
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
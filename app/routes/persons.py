from fastapi import APIRouter, HTTPException
from app.database import driver  
from typing import List
from app.models.schemas import PersonCreate, PersonUpdate, PersonDelete, PersonOut

router = APIRouter()


# ---------------- READ NODES ----------------
@router.get("/persons", response_model=List[PersonOut])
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
def add_person(person: PersonCreate):
    """Add a new person and optionally connect to multiple friends"""
    try:
        with driver.session() as session:
            session.run("MERGE (p:Person {name: $name})", name=person.name)
            if person.friends_with:
                for friend in person.friends_with:
                    session.run("""
                    MATCH (p:Person {name: $name})
                    MATCH (f:Person {name: $friend})
                    MERGE (p)-[:FRIEND]->(f)
                    """, name=person.name, friend=friend)
        return {"message": f"Person '{person.name}' added successfully!"}
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------------- UPDATE NODE ----------------
@router.put("/update_person")
def update_person(person: PersonUpdate):
    """Update a person's name and optionally update friends"""
    try:
        with driver.session() as session:
            # Rename node and verify existence
            rec = session.run(
                "MATCH (p:Person {name: $old}) SET p.name = $new RETURN COUNT(p) AS updated",
                old=person.old_name,
                new=person.new_name
            ).single()
            if not rec or rec["updated"] == 0:
                raise HTTPException(status_code=404, detail="Person not found")

            if person.friends_with is not None:
                # Remove existing FRIEND relationships from this person
                session.run(
                    "MATCH (p:Person {name: $name})-[r:FRIEND]->() DELETE r",
                    name=person.new_name
                )
                # Recreate based on provided list (empty list => none)
                for friend in person.friends_with:
                    session.run("""
                    MATCH (p:Person {name: $name})
                    MATCH (f:Person {name: $friend})
                    MERGE (p)-[:FRIEND]->(f)
                    """, name=person.new_name, friend=friend)
        message = f"Person '{person.old_name}' updated to '{person.new_name}' successfully!"
        return {"message": message}
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------------- DELETE NODE ----------------
@router.delete("/delete_person")
def delete_person(person: PersonDelete):
    try:
        with driver.session() as session:
            result = session.run("""
            MATCH (p:Person {name: $name})
            DETACH DELETE p
            """, name=person.name)
            
            summary = result.consume()
            
            if summary.counters.nodes_deleted == 0:
                raise HTTPException(status_code=404, detail="Person not found")

        return {"message": f"Person '{person.name}' deleted successfully!"}

    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
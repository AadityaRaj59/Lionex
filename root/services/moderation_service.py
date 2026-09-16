from utils.database import db


# ================= GET USER =================

def get_user(username):

    conn = db()

    user = conn.execute("""
        SELECT *
        FROM users
        WHERE username=%s
    """, (
        username,
    )).fetchone()

    conn.close()

    return user


# ================= VERIFY USER =================

def verify_user(username):

    conn = db()

    user = get_user(username)

    if not user:
        return False

    if user["role"] == "super_admin":
        return False

    conn.execute("""
        UPDATE users
        SET verified=1
        WHERE username=%s
    """, (
        username,
    ))

    conn.commit()
    conn.close()

    return True


# ================= UNVERIFY USER =================

def unverify_user(username):

    conn = db()

    user = get_user(username)

    if not user:
        return False

    if user["role"] == "super_admin":
        return False

    conn.execute("""
        UPDATE users
        SET verified=0
        WHERE username=%s
    """, (
        username,
    ))

    conn.commit()
    conn.close()

    return True


# ================= BAN USER =================

def ban_user(username):

    conn = db()

    user = get_user(username)

    if not user:
        return False

    if user["role"] == "super_admin":
        return False

    conn.execute("""
        UPDATE users
        SET banned=1
        WHERE username=%s
    """, (
        username,
    ))

    conn.commit()
    conn.close()

    return True


# ================= UNBAN USER =================

def unban_user(username):

    conn = db()

    user = get_user(username)

    if not user:
        return False

    conn.execute("""
        UPDATE users
        SET banned=0
        WHERE username=%s
    """, (
        username,
    ))

    conn.commit()
    conn.close()

    return True


# ================= PROMOTE USER =================

def promote_user(username):

    conn = db()

    user = get_user(username)

    if not user:
        return False

    role = user["role"]

    if role == "super_admin":
        return False

    new_role = role

    if role == "user":
        new_role = "moderator"

    elif role == "moderator":
        new_role = "admin"

    conn.execute("""
        UPDATE users
        SET role=%s
        WHERE username=%s
    """, (
        new_role,
        username
    ))

    conn.commit()
    conn.close()

    return True


# ================= DEMOTE USER =================

def demote_user(username):

    conn = db()

    user = get_user(username)

    if not user:
        return False

    role = user["role"]

    if role == "super_admin":
        return False

    new_role = role

    if role == "admin":
        new_role = "moderator"

    elif role == "moderator":
        new_role = "user"

    conn.execute("""
        UPDATE users
        SET role=%s
        WHERE username=%s
    """, (
        new_role,
        username
    ))

    conn.commit()
    conn.close()

    return True


# ================= SOFT DELETE USER =================

def delete_user(username):

    conn = db()

    user = get_user(username)

    if not user:
        return False

    if user["role"] == "super_admin":
        return False

    conn.execute("""
        UPDATE users
        SET deleted=1
        WHERE username=%s
    """, (
        username,
    ))

    conn.commit()
    conn.close()

    return True


# ================= HIDE USER =================

def hide_user(username):

    conn = db()

    user = get_user(username)

    if not user:
        return False

    conn.execute("""
        UPDATE users
        SET hidden=1
        WHERE username=%s
    """, (
        username,
    ))

    conn.commit()
    conn.close()

    return True


# ================= UNHIDE USER =================

def unhide_user(username):

    conn = db()

    user = get_user(username)

    if not user:
        return False

    conn.execute("""
        UPDATE users
        SET hidden=0
        WHERE username=%s
    """, (
        username,
    ))

    conn.commit()
    conn.close()

    return True

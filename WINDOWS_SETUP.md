# Windows Setup Guide

How to run the Super Shop Management System on Windows and see the database in VS Code.

---

## Part 1: Install the tools

### Step 1: Install Python

1. Go to https://www.python.org/downloads/
2. Download the latest Python 3 for Windows.
3. Run the installer.
4. **Important:** On the first screen, tick **"Add python.exe to PATH"**.
5. Click **Install Now**.

Check it works. Open **Command Prompt** and type:

```
python --version
```

You should see something like `Python 3.12.x`.

### Step 2: Install VS Code

1. Go to https://code.visualstudio.com/
2. Download and install VS Code for Windows.

---

## Part 2: Get the project

### Step 3: Copy the project folder

Copy the whole project folder to your Windows computer (USB, zip, Google Drive or git).

**Do not copy the `venv` folder.** A `venv` made on Mac does not work on Windows. If you already copied it, delete it.

### Step 4: Open the project in VS Code

1. Open VS Code.
2. Click **File > Open Folder**.
3. Choose the project folder (the folder that has `manage.py` in it).
4. Open the terminal: **Terminal > New Terminal** (or press ``Ctrl+` ``).

---

## Part 3: Run the project

Type each command in the VS Code terminal, in this order.

### Step 5: Create a virtual environment

```
python -m venv venv
```

### Step 6: Turn on the virtual environment

```
venv\Scripts\activate
```

You should now see `(venv)` at the start of the line.

**If you get a red error** that says "running scripts is disabled on this system", run this once, then try Step 6 again:

```
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Type `Y` and press Enter if it asks.

### Step 7: Install Django

```
pip install -r requirements.txt
```

### Step 8: Create the database

```
python manage.py migrate
```

This creates the `db.sqlite3` file (or updates it if you copied one).

### Step 9: Add sample data (optional)

```
python manage.py seed
```

This makes two users:

| Role    | Username  | Password   |
|---------|-----------|------------|
| Admin   | admin     | admin123   |
| Cashier | cashier01 | cashier123 |

### Step 10: Start the server

```
python manage.py runserver
```

### Step 11: Open the website

Open your browser and go to:

```
http://127.0.0.1:8000
```

Log in with `admin` / `admin123`.

To stop the server, click the terminal and press `Ctrl+C`.

---

## Part 4: See the database in VS Code

All the data is in one file: `db.sqlite3` in the project folder.

### Option A: Just look at the tables (easiest)

1. In VS Code, click the **Extensions** icon on the left (or press `Ctrl+Shift+X`).
2. Search for **SQLite Viewer** (by Florian Klampfer).
3. Click **Install**.
4. In the file list on the left, click `db.sqlite3`.
5. The tables open. Click a table name to see its rows.

### Option B: Write SQL queries

1. Open **Extensions** (`Ctrl+Shift+X`).
2. Search for **SQLite** (by alexcvzz).
3. Click **Install**.
4. Press `Ctrl+Shift+P`, type `SQLite: Open Database`, and press Enter.
5. Choose `db.sqlite3`.
6. A panel called **SQLITE EXPLORER** appears at the bottom of the left sidebar. Click it to see the tables.
7. Right-click the database name and choose **New Query**.
8. Type your SQL. Example:

   ```sql
   SELECT * FROM shop_product;
   ```

9. Press `Ctrl+Shift+P`, type `SQLite: Run Query`, and press Enter.
10. The result shows in a new tab.

If the extension asks for `sqlite3` and fails, see "sqlite3 not found" below.

### Table names

| Table           | What is inside         |
|-----------------|------------------------|
| `shop_product`  | Products               |
| `shop_category` | Categories             |
| `shop_supplier` | Suppliers              |
| `shop_stockin`  | Stock In records       |
| `shop_sale`     | Sales (one per invoice)|
| `shop_saleitem` | Items in each sale     |
| `auth_user`     | Users (admin, cashier) |

### Useful queries

```sql
-- All products
SELECT * FROM shop_product;

-- Last 10 sales
SELECT * FROM shop_sale ORDER BY id DESC LIMIT 10;

-- All users
SELECT id, username, is_staff FROM auth_user;
```

---

## Common problems

**`python` is not recognized**
You did not tick "Add python.exe to PATH". Run the Python installer again, choose **Modify**, and tick "Add Python to environment variables". Then close and reopen VS Code.

**`No module named django`**
The virtual environment is off. Run `venv\Scripts\activate` again, then try again.

**"running scripts is disabled on this system"**
Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then activate again (Step 6).

**Port 8000 is already in use**
Run the server on another port: `python manage.py runserver 8080`, then open `http://127.0.0.1:8080`.

**sqlite3 not found** (when you use `python manage.py dbshell` or the SQLite extension)
Windows does not include `sqlite3.exe`.
1. Go to https://www.sqlite.org/download.html
2. Under **Precompiled Binaries for Windows**, download the `sqlite-tools-win-x64-....zip` file.
3. Unzip it to `C:\sqlite`.
4. Add `C:\sqlite` to PATH: search Windows for **"Edit the system environment variables"** > **Environment Variables** > under User variables select **Path** > **Edit** > **New** > type `C:\sqlite` > **OK**.
5. Close and reopen VS Code.

SQLite Viewer (Option A) does not need this.

---

## Every time you come back

You only need these commands next time:

```
venv\Scripts\activate
python manage.py runserver
```

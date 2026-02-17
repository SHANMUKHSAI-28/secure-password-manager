import MySQLdb
import getpass
import os

def create_db_and_update_env():
    print("\n--- MySQL Setup Helper ---")
    print("To run the project, we need to create the 'password_manager' database and set the password in .env")
    print("Please enter your local MySQL 'root' password below.")
    
    try:
        # Using input() instead of getpass() because getpass() can sometimes be invisible/buggy in some IDE terminals
        # and we want to ensure the user sees what they are typing if they are having trouble.
        # Security note: In a production CLI we'd use getpass, but for a setup helper script, visibility helps debugging.
        password = input("Enter MySQL root password: ")
    except Exception as e:
        print(f"Error reading input: {e}")
        return

    # 1. Create Database
    try:
        print(f"\nConnecting to MySQL at localhost...")
        conn = MySQLdb.connect(host="localhost", user="root", passwd=password)
        cursor = conn.cursor()
        cursor.execute("CREATE DATABASE IF NOT EXISTS password_manager")
        print("SUCCESS: Database 'password_manager' created (or already exists).")
        conn.close()
    except MySQLdb.OperationalError as e:
        print(f"ERROR: Could not connect to MySQL. {e}")
        print("Please check your password and ensure MySQL is running.")
        return

    # 2. Update .env
    env_path = '.env'
    if not os.path.exists(env_path):
        print(f"WARNING: {env_path} not found in current directory.")
        return

    print(f"\nUpdating {env_path} with your password...")
    try:
        with open(env_path, 'r') as f:
            lines = f.readlines()
        
        new_lines = []
        password_set = False
        for line in lines:
            if line.startswith('MYSQL_PASSWORD='):
                new_lines.append(f'MYSQL_PASSWORD={password}\n')
                password_set = True
            else:
                new_lines.append(line)
        
        if not password_set:
            new_lines.append(f'MYSQL_PASSWORD={password}\n')

        with open(env_path, 'w') as f:
            f.writelines(new_lines)
        print("SUCCESS: .env file updated.")
        print("\nSetup complete! You can now run the project.")
    except Exception as e:
        print(f"ERROR updating .env: {e}")

if __name__ == "__main__":
    create_db_and_update_env()

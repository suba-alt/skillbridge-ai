from database import test_connection

if test_connection():
    print("SkillBridge AI database is ready!")
else:
    print("Please check your database configuration.")
const databaseName = process.env.MONGO_DATABASE_NAME;
const username = process.env.MONGO_DATABASE_USER;
const password = process.env.MONGO_DATABASE_PASSWORD;

if (!databaseName || !username || !password) {
    throw new Error(
        "MongoDB application credentials are required"
    );
}

const applicationDatabase = db.getSiblingDB(databaseName);

applicationDatabase.createUser({
    user: username,
    pwd: password,
    roles: [
        {
            role: "readWrite",
            db: databaseName
        }
    ]
});
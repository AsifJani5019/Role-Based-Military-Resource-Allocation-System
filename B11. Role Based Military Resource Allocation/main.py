from app import app
import routes

if __name__ == '__main__':
    # This block runs the development server
    # debug=True is good for development as it auto-reloads on code changes
    app.run(debug=True)
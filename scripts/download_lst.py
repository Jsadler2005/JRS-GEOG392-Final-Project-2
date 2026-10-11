
import requests

def test_nasa_connection():
    """Check whether NASA's Earthdata website can be reached."""
    url = "https://appeears.earthdatacloud.nasa.gov/"

    try:
        response = requests.get(url, timeout=30)
        print("NASA AppEEARS website responded!")
        print("HTTP status code:", response.status_code)

    except requests.RequestException as error:
        print("The connection test failed.")
        print("Error:", error)


if __name__ == "__main__":
    test_nasa_connection()

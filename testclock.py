from clock import get_clock_drawing_data

# Safely call the function
try:
    data = get_clock_drawing_data()

    # Ensure data is a dictionary
    if isinstance(data, dict):
        print("Similarity Index:", data.get("clock_similarity_index", "Unavailable"))
        print("Average Pressure:", data.get("clock_average_pressure", "Unavailable"))
    else:
        print("[!] get_clock_drawing_data() did not return a dict.")

except Exception as e:
    print(f"[ERROR] Exception occurred while fetching clock data: {e}")

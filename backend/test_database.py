from database import initialize_database, get_dashboard_stats, get_recent_scans

initialize_database()

print("Dashboard:", get_dashboard_stats())
print("Recent scans:", get_recent_scans())

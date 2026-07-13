from bot import connect_google_sheets
worksheet, _, _ = connect_google_sheets()
headers = worksheet.get_all_values()[0]
print("Current headers:", headers)
# Update headers
worksheet.update_cell(1, 5, "Nota Chat")
worksheet.update_cell(1, 6, "Motivo Chat")
worksheet.update_cell(1, 7, "Nota Histórico")
worksheet.update_cell(1, 8, "Motivo Histórico")
print("Headers updated.")

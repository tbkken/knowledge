import pandas as pd

# Read Excel file
xl = pd.ExcelFile('data.xlsx')

print('Excel sheets:', xl.sheet_names)
print('\nData count per sheet:')

total = 0
for sheet in xl.sheet_names:
    df = pd.read_excel('data.xlsx', sheet_name=sheet)
    count = len(df)
    total += count
    print(f'  {sheet}: {count} records')

    # Show first few rows
    print(f'\n  First 3 rows of {sheet}:')
    print(df.head(3).to_string(index=False))
    print()

print(f'\nTotal: {total} records')

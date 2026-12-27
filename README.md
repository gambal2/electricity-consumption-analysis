# Electricity Consumption Analysis

I took a year of electricity readings from three zones in Morocco, 52,416 of them, and worked out when people use the most power. The answer is 8 PM, every day of the week, and July is the heaviest month.

[View the project page](https://gambal2.github.io/electricity-consumption-analysis/) or open the [interactive dashboard](https://gambal2.github.io/electricity-consumption-analysis/electricity_dashboard.html).

![Electricity Consumption Analysis](Electricity_Consumption_Analysis_Thumbnail.png)

## The project

For this guided project I played a Demand Analyst at Morocco's National Power Co. The company is planning infrastructure upgrades and wants to know when the load peaks, so it can invest where outages are most likely.

The data is one reading every 10 minutes for almost all of 2017, split across three power zones. I used pandas to prepare it, matplotlib for the line chart and seaborn for the heatmap.

Evenings are the pressure point. Use climbs from about 50,000 kWh per reading at 6 AM to 98,000 at 8 PM, so it nearly doubles in a day. Sunday is the lightest day, about 6% below the rest of the week, but by 8 PM it has almost caught up.

The season matters too. July averages 38% more than December, and a lot of that is Zone 3, which uses 2.6 times as much in July. If I were deciding where to look first, it would be Zone 3 on summer evenings.

I also built an interactive dashboard, in both HTML and Python, where you can filter by month and zone.

**Tools:** Python, pandas, matplotlib, seaborn, Plotly, Dash, HTML, CSS, JavaScript

## Objectives, tasks and how I solved them

### Objective 1: Prepare the data for analysis

**Read in 4 columns from the powerconsumption.csv file and cast 'Datetime' as a datetime datatype**<br>
The file has nine columns and I only needed the date and the three zones. `usecols` picked those and `parse_dates` handled the conversion while loading. Then I checked the data before trusting it: no missing values, no duplicates, and every row is exactly 10 minutes after the last. It stops on December 30, so the last day of the year isn't in here.

**Create a 'total_consumption' column which represents the sum of the three 'PowerConsumption' columns**<br>
I added the three zones together row by row with `sum(axis=1)`.

**Create two columns by extracting the dateparts from the 'Datetime' column**<br>
`day_of_week` runs from 0 for Monday to 6 for Sunday, and `hour` runs from 0 to 23. The heatmap in Objective 3 is built on these two.

![Preview of the dataset](screenshots/182.png)

### Objective 2: Visualize consumption over time

**Resample the data into 1 hour increments**<br>
Six readings went into each hour, which took 52,416 rows down to 8,736. I averaged them instead of adding them up, so the hourly numbers stay on the same scale as everything else in the project.

**Filter the data down to the month of January 2017**<br>
With the date as the index, `hourly.loc["2017-01"]` was enough. That's 744 hours.

**Create a stacked line chart using the 'PowerConsumption' columns**<br>
I stacked the zones so the top edge shows the total. January repeats the same shape every day: low overnight, flat through the day, then a sharp evening spike. The busiest hour was 6 PM on January 18. The quietest was 7 AM on New Year's Day, which makes sense.

![January 2017 consumption by zone](screenshots/183.png)

**What I found:** Zone 1 is the biggest user, with about 46% of January's total.

### Objective 3: Visualize consumption seasonality

**Create a pivot table where the rows are day of week, the columns are the hour of day, and the values represent the average total consumption**<br>
One `pivot_table` call gave me 7 rows by 24 columns, so each cell is the average for one hour of one weekday.

**Create a heatmap using the pivot table**<br>
seaborn drew it straight from the table. The 7 to 9 PM columns stand out right away.

**What trends or patterns do you notice in power consumption?**<br>
The evening peak shows up on all seven days. Sunday mornings are the quietest part of the week, while Saturday looks like any weekday. Friday has a small dip at noon that no other day has. The data doesn't say why, so I left it as an observation. The peak also moves a little: it comes closer to 6 PM in November and December.

**Challenge: Instead of integers, use the names for each day of the week**<br>
I renamed the rows with Python's `calendar.day_name` and drew the heatmap again.

![Heatmap of consumption by day and hour](screenshots/184.png)

### Final question: What was the average total electricity consumption on Monday at 1AM?

**61,755 kWh** per 10-minute reading. It was already in the pivot table, in the Monday row under hour 1.

### Interactive dashboard

![Interactive dashboard](screenshots/185.png)

## Files

| File | What it is |
|---|---|
| `Electricity_Consumption_Analysis.ipynb` | The full analysis, with outputs |
| `electricity_dashboard.html` | Interactive dashboard, opens in a browser |
| `electricity_dashboard.py` | The same dashboard in Python (Dash) |
| `index.html` | The project page |
| `build_html.py`, `build_showcase.py` | Scripts that build the two HTML pages |
| `powerconsumption.csv` | The data, with a data dictionary |

## Run it

```bash
pip install -r requirements.txt
python electricity_dashboard.py
```

## Data

Morocco electricity consumption, from the [Maven Analytics dataset](https://maven-datasets.s3.amazonaws.com/Morocco+Electricity+Consumption/Electricity+Consumption.zip). This was a guided project.

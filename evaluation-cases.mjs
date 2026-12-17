// Fictional CVs and postings. Evidence indexes are one-based; null means no support.
// Labels refer to evidence in the text, not ability, fit, or hiring eligibility.
export const cases = [
  {
    id: 'c01', split: 'calibration',
    cv: ['Built a Python script to clean survey exports.', 'Created a dashboard in Tableau for a class project.', 'Currently learning SQL.', 'Wrote a README with setup instructions.'],
    requirements: [['Python', 1], ['Data visualization', 2], ['SQL', null], ['Documentation', 4], ['Java', null]],
  },
  {
    id: 'c02', split: 'calibration',
    cv: ['Used PostgreSQL joins to reconcile order records.', 'Built a C++ queue simulator.', 'No experience with Docker.', 'Summarized weekly sales with pivot tables in Excel.'],
    requirements: [['SQL', 1], ['C++', 2], ['Docker', null], ['Excel', 4], ['C#', null]],
  },
  {
    id: 'c03', split: 'calibration',
    cv: ['Removed duplicate rows and standardized date formats in a survey file.', 'Presented findings in a five-minute class talk.', 'Attended an AWS overview webinar.', 'Used Git branches to manage changes.'],
    requirements: [['Data cleaning', 1], ['Public speaking', 2], ['AWS deployment', null], ['Git', 4], ['Python', null]],
  },
  {
    id: 'c04', split: 'calibration',
    cv: ['Ran a hypothesis test on two classroom datasets in R.', 'Built charts with ggplot2.', 'Read a tutorial about Spark but did not run it.', 'Recorded issues and decisions in a project log.'],
    requirements: [['Hypothesis testing', 1], ['Data visualization', 2], ['Spark', null], ['Project documentation', 4], ['Power BI', null]],
  },
  {
    id: 'e01', split: 'evaluation',
    cv: ['Wrote a Python script to combine monthly CSV files.', 'Built an interactive dashboard in Power BI.', 'No production experience with Azure.', 'Checked duplicate order IDs and corrected date formats.'],
    requirements: [['Python', 1], ['Data visualization', 2], ['Azure', null], ['Data cleaning', 4], ['Docker', null]],
  },
  {
    id: 'e02', split: 'evaluation',
    cv: ['Queried course data with SQL joins and window functions.', 'Used JavaScript to build a browser form.', 'Learning Tableau through videos.', 'Helped a teammate reproduce a bug and wrote the steps down.'],
    requirements: [['SQL', 1], ['Java', null], ['Tableau', null], ['Bug reporting', 4], ['JavaScript', 2]],
  },
  {
    id: 'e03', split: 'evaluation',
    cv: ['Compared conversion rates across two randomly assigned page variants.', 'Presented weekly findings to a student club.', 'Watched a Docker demo.', 'Used Excel formulas to track sign-ups.'],
    requirements: [['A/B testing', 1], ['Communication', 2], ['Docker', null], ['Excel', 4], ['Power BI', null]],
  },
  {
    id: 'e04', split: 'evaluation',
    cv: ['Built a PowerPoint presentation about cloud service pricing.', 'Trained a scikit-learn classifier and checked its holdout accuracy.', 'Kept code and reviews in Git.', 'Completed a one-week Python class project.'],
    requirements: [['Cloud deployment', null], ['Model evaluation', 2], ['Git', 3], ['Three years of Python experience', null], ['PowerPoint', 1]],
  },
  {
    id: 'e05', split: 'evaluation',
    cv: ['Mapped raw customer fields into a documented data dictionary.', 'Took part in a Python orientation.', 'Made charts in Tableau for a campus survey.', 'Used PostgreSQL to group records by month.'],
    requirements: [['Data documentation', 1], ['Python', null], ['Tableau', 3], ['SQL', 4], ['Data engineering', null]],
  },
  {
    id: 'e06', split: 'evaluation',
    cv: ['Wrote SQL queries to flag duplicated invoice IDs.', 'Never deployed a Docker container.', 'Prepared a short summary for a nontechnical audience.', 'Used C# to develop a class scheduling app.'],
    requirements: [['Data quality checks', 1], ['Docker', null], ['Written communication', 3], ['C#', 4], ['C++', null]],
  },
  {
    id: 'e07', split: 'evaluation',
    cv: ['Built a monthly report with Excel pivot tables.', 'Imported an API response and converted it into a CSV file.', 'Interested in machine learning.', 'Presented a dashboard made in Power BI.'],
    requirements: [['Excel', 1], ['API integration', 2], ['Machine learning', null], ['Power BI', 4], ['SQL', null]],
  },
  {
    id: 'e08', split: 'evaluation',
    cv: ['Used R to compute confidence intervals on survey results.', 'Did not use Tableau; charts were made with ggplot2.', 'Attended a talk about PostgreSQL administration.', 'Wrote a reproducible report with code and figures.'],
    requirements: [['Confidence intervals', 1], ['Tableau', null], ['PostgreSQL', null], ['Reproducible reporting', 4], ['Data visualization', 2]],
  },
];

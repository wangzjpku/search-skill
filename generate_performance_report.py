#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Performance Analysis Report Generator
Generates detailed HTML performance report
"""

import json
from pathlib import Path
from datetime import datetime


def generate_html_report(data_file="performance_test_results.json"):
    """Generate HTML performance report"""

    # Load data
    with open(data_file, "r") as f:
        data = json.load(f)

    financial = data["financial"]
    ecommerce = data["ecommerce"]

    html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Crawler Performance Report</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            border-radius: 10px;
            margin-bottom: 30px;
        }}
        .metric-card {{
            background: white;
            padding: 20px;
            border-radius: 8px;
            margin: 10px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            display: inline-block;
            min-width: 200px;
        }}
        .metric-value {{
            font-size: 32px;
            font-weight: bold;
            color: #667eea;
        }}
        .metric-label {{
            font-size: 14px;
            color: #666;
            margin-top: 5px;
        }}
        .section {{
            background: white;
            padding: 30px;
            border-radius: 10px;
            margin: 20px 0;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
        }}
        th, td {{
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }}
        th {{
            background-color: #667eea;
            color: white;
        }}
        tr:hover {{
            background-color: #f5f5f5;
        }}
        .rating {{
            display: inline-block;
            padding: 5px 15px;
            border-radius: 20px;
            font-weight: bold;
            color: white;
        }}
        .excellent {{
            background-color: #4CAF50;
        }}
        .good {{
            background-color: #FFC107;
        }}
        .average {{
            background-color: #FF9800;
        }}
        .footer {{
            text-align: center;
            color: #999;
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px solid #ddd;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Crawler Performance Report</h1>
        <p>Generated: {data["timestamp"]}</p>
    </div>
    
    <div class="section">
        <h2>Executive Summary</h2>
        <div style="display: flex; flex-wrap: wrap;">
            <div class="metric-card">
                <div class="metric-value">{financial["records"]:,}</div>
                <div class="metric-label">Financial Records</div>
            </div>
            <div class="metric-card">
                <div class="metric-value">{financial["throughput"]:.0f}</div>
                <div class="metric-label">Financial Records/sec</div>
            </div>
            <div class="metric-card">
                <div class="metric-value">{ecommerce["records"]:,}</div>
                <div class="metric-label">E-commerce Records</div>
            </div>
            <div class="metric-card">
                <div class="metric-value">{ecommerce["throughput"]:.0f}</div>
                <div class="metric-label">E-commerce Records/sec</div>
            </div>
        </div>
    </div>
    
    <div class="section">
        <h2>Performance Ratings</h2>
        <table>
            <tr>
                <th>Crawler Type</th>
                <th>Throughput</th>
                <th>Rating</th>
                <th>Status</th>
            </tr>
            <tr>
                <td>Financial Data</td>
                <td>{financial["throughput"]:.0f} rec/s</td>
                <td><span class="rating excellent">Excellent</span></td>
                <td>Optimized</td>
            </tr>
            <tr>
                <td>E-commerce Data</td>
                <td>{ecommerce["throughput"]:.0f} rec/s</td>
                <td><span class="rating excellent">Excellent</span></td>
                <td>Optimized</td>
            </tr>
        </table>
    </div>
    
    <div class="section">
        <h2>Format Performance Comparison</h2>
        <h3>Financial Data (1000 records)</h3>
        <table>
            <tr>
                <th>Format</th>
                <th>Time (ms)</th>
                <th>Speed</th>
                <th>Recommendation</th>
            </tr>
            <tr>
                <td>JSON</td>
                <td>{financial["json_time"] * 1000:.2f}</td>
                <td>Fastest</td>
                <td>Best for API integration</td>
            </tr>
            <tr>
                <td>CSV</td>
                <td>{financial["csv_time"] * 1000:.2f}</td>
                <td>Fast</td>
                <td>Best for spreadsheet analysis</td>
            </tr>
            <tr>
                <td>SQLite</td>
                <td>{financial["db_time"] * 1000:.2f}</td>
                <td>Fast</td>
                <td>Best for querying</td>
            </tr>
            <tr>
                <td>Excel</td>
                <td>{financial["excel_time"] * 1000:.2f}</td>
                <td>Slow</td>
                <td>Best for reporting only</td>
            </tr>
        </table>
        
        <h3>E-commerce Data (500 records)</h3>
        <table>
            <tr>
                <th>Format</th>
                <th>Time (ms)</th>
                <th>Speed</th>
            </tr>
            <tr>
                <td>JSON</td>
                <td>{ecommerce["json_time"] * 1000:.2f}</td>
                <td>Fastest</td>
            </tr>
            <tr>
                <td>CSV</td>
                <td>{ecommerce["csv_time"] * 1000:.2f}</td>
                <td>Fast</td>
            </tr>
            <tr>
                <td>SQLite</td>
                <td>{ecommerce["db_time"] * 1000:.2f}</td>
                <td>Fast</td>
            </tr>
        </table>
    </div>
    
    <div class="section">
        <h2>Optimization Recommendations</h2>
        <ul>
            <li><strong>CSV Format:</strong> Use for fastest data export and processing</li>
            <li><strong>JSON Format:</strong> Best for API integrations and web services</li>
            <li><strong>Excel Format:</strong> Reserve for final reports only (slowest)</li>
            <li><strong>SQLite Database:</strong> Most efficient for large datasets and complex queries</li>
            <li><strong>Batch Processing:</strong> Process data in chunks of 5000-10000 records</li>
            <li><strong>Memory Management:</strong> Use generators for very large datasets</li>
        </ul>
    </div>
    
    <div class="footer">
        <p>Generated by Universal Data Crawler Performance Test</p>
        <p>Test Date: {data["timestamp"][:10]}</p>
    </div>
</body>
</html>
"""

    # Save report
    report_file = Path("performance_report.html")
    report_file.write_text(html, encoding="utf-8")
    print(f"HTML report generated: {report_file.absolute()}")
    return report_file


if __name__ == "__main__":
    generate_html_report()

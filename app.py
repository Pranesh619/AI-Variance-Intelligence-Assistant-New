# ============================================================
# FILE: app.py
# PURPOSE: Main Variance Dashboard Application
# HOW TO RUN: python app.py
# THEN OPEN: http://127.0.0.1:8050 in your browser
# ============================================================

import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from dash import Dash, html, dcc, Input, Output, State, dash_table
import dash_bootstrap_components as dbc
from datetime import datetime
import os

# ── Initialize App ──────────────────────────────────────────
app = Dash(
    __name__,
    external_stylesheets=[dbc.themes.DARKLY],
    suppress_callback_exceptions=True
)
app.title = "Variance Monitoring Dashboard"
server = app.server  # For deployment

# ── Tolerance Limits (Configurable) ─────────────────────────
TOLERANCES = {
    'Material': 5.0,    # ±5%
    'Labor':    3.0,    # ±3%
    'Overhead': 8.0,    # ±8%
    'Total':    10.0    # ±10%
}

# Color scheme
COLORS = {
    'CRITICAL': '#e74c3c',
    'WARNING':  '#f39c12',
    'NORMAL':   '#2ecc71',
    'bg':       '#0f1117',
    'card':     '#1a1f2e',
    'blue':     '#3498db'
}

# ── Load Data ────────────────────────────────────────────────
def load_data():
    """Load and preprocess variance data"""
    try:
        df = pd.read_csv('data/variance_data.csv')
        df['Date'] = pd.to_datetime(df['Date'])
        return df
    except FileNotFoundError:
        print("⚠️ Data file not found. Generating sample data...")
        from data_generator import generate_variance_data
        return generate_variance_data()

df = load_data()

# ── Helper Functions ─────────────────────────────────────────
def get_status_color(status):
    return COLORS.get(status, '#ffffff')

def format_currency(amount):
    return f"₹{amount:,.0f}"

def format_pct(pct):
    sign = "+" if pct > 0 else ""
    return f"{sign}{pct:.1f}%"

# ── KPI Calculations ─────────────────────────────────────────
def calculate_kpis(filtered_df):
    total_batches    = len(filtered_df)
    critical_count   = len(filtered_df[filtered_df['Total_Status'] == 'CRITICAL'])
    warning_count    = len(filtered_df[filtered_df['Total_Status'] == 'WARNING'])
    normal_count     = len(filtered_df[filtered_df['Total_Status'] == 'NORMAL'])
    total_excess_cost = filtered_df[filtered_df['Total_Var_Amount'] > 0]['Total_Var_Amount'].sum()
    
    return {
        'total_batches':    total_batches,
        'critical_count':   critical_count,
        'warning_count':    warning_count,
        'normal_count':     normal_count,
        'total_excess_cost': total_excess_cost
    }

# ============================================================
# DASHBOARD LAYOUT
# ============================================================

app.layout = dbc.Container([
    
    # ── HEADER ───────────────────────────────────────────────
    dbc.Row([
        dbc.Col([
            html.Div([
                html.Div([
                    html.Span("🏭 ", style={'fontSize': '28px'}),
                    html.Span("ABC Manufacturing Ltd.", 
                             style={'fontSize': '22px', 'fontWeight': 'bold',
                                    'color': '#3498db'}),
                ]),
                html.H1("Production Cost Variance Monitoring Dashboard",
                        className="header-title"),
                html.P(
                    f"📅 Live Monitoring | Tolerance: Material ±{TOLERANCES['Material']}% | "
                    f"Labor ±{TOLERANCES['Labor']}% | "
                    f"Overhead ±{TOLERANCES['Overhead']}% | "
                    f"Total ±{TOLERANCES['Total']}%",
                    className="header-subtitle"
                ),
            ], className="main-header")
        ])
    ]),
    
    # ── FILTERS ──────────────────────────────────────────────
    dbc.Row([
        dbc.Col([
            html.Div([
                html.H6("🔍 FILTERS", style={'color': '#3498db', 'marginBottom': '10px'}),
                dbc.Row([
                    dbc.Col([
                        html.Label("Select Plant:", style={'color': '#a0aec0', 'fontSize': '12px'}),
                        dcc.Dropdown(
                            id='plant-filter',
                            options=[{'label': '🏭 All Plants', 'value': 'All'}] +
                                    [{'label': p, 'value': p} for p in sorted(df['Plant'].unique())],
                            value='All',
                            style={'backgroundColor': '#2d3748', 'color': '#ffffff'},
                            clearable=False
                        )
                    ], width=3),
                    dbc.Col([
                        html.Label("Select Period:", style={'color': '#a0aec0', 'fontSize': '12px'}),
                        dcc.Dropdown(
                            id='period-filter',
                            options=[{'label': '📅 All Periods', 'value': 'All'}] +
                                    [{'label': p, 'value': p} for p in df['Period'].unique()],
                            value='All',
                            style={'backgroundColor': '#2d3748'},
                            clearable=False
                        )
                    ], width=3),
                    dbc.Col([
                        html.Label("Select Product:", style={'color': '#a0aec0', 'fontSize': '12px'}),
                        dcc.Dropdown(
                            id='product-filter',
                            options=[{'label': '📦 All Products', 'value': 'All'}] +
                                    [{'label': p, 'value': p} for p in sorted(df['Product'].unique())],
                            value='All',
                            style={'backgroundColor': '#2d3748'},
                            clearable=False
                        )
                    ], width=3),
                    dbc.Col([
                        html.Label("Alert Status:", style={'color': '#a0aec0', 'fontSize': '12px'}),
                        dcc.Dropdown(
                            id='status-filter',
                            options=[
                                {'label': '🔴 Critical Only', 'value': 'CRITICAL'},
                                {'label': '🟡 Warning Only', 'value': 'WARNING'},
                                {'label': '🟢 Normal Only',  'value': 'NORMAL'},
                                {'label': '📊 All Status',   'value': 'All'},
                            ],
                            value='All',
                            style={'backgroundColor': '#2d3748'},
                            clearable=False
                        )
                    ], width=3),
                ])
            ], className="section-card")
        ])
    ], className="mb-3"),
    
    # ── CRITICAL ALERT BANNER ────────────────────────────────
    dbc.Row([
        dbc.Col([
            html.Div(id='alert-banner')
        ])
    ]),
    
    # ── KPI CARDS ────────────────────────────────────────────
    dbc.Row([
        dbc.Col(html.Div(id='kpi-total'),    width=2),
        dbc.Col(html.Div(id='kpi-critical'), width=2),
        dbc.Col(html.Div(id='kpi-warning'),  width=2),
        dbc.Col(html.Div(id='kpi-normal'),   width=2),
        dbc.Col(html.Div(id='kpi-cost'),     width=4),
    ], className="mb-4"),
    
    # ── CHARTS ROW 1 ─────────────────────────────────────────
    dbc.Row([
        # Plant Performance Heatmap
        dbc.Col([
            html.Div([
                html.H6("🏭 Plant Performance Overview", className="section-title"),
                dcc.Graph(id='plant-heatmap', style={'height': '300px'})
            ], className="section-card")
        ], width=6),
        
        # Variance Distribution Pie
        dbc.Col([
            html.Div([
                html.H6("📊 Alert Status Distribution", className="section-title"),
                dcc.Graph(id='status-pie', style={'height': '300px'})
            ], className="section-card")
        ], width=3),
        
        # Tolerance Gauge
        dbc.Col([
            html.Div([
                html.H6("🎯 Average Variance vs Tolerance", className="section-title"),
                dcc.Graph(id='tolerance-gauge', style={'height': '300px'})
            ], className="section-card")
        ], width=3),
    ], className="mb-3"),
    
    # ── CHARTS ROW 2 ─────────────────────────────────────────
    dbc.Row([
        # Trend Chart
        dbc.Col([
            html.Div([
                html.H6("📈 Variance Trend by Period", className="section-title"),
                dcc.Graph(id='trend-chart', style={'height': '280px'})
            ], className="section-card")
        ], width=8),
        
        # Top Problematic Batches
        dbc.Col([
            html.Div([
                html.H6("⚠️ Top 5 Abnormal Batches", className="section-title"),
                html.Div(id='top-batches-list')
            ], className="section-card")
        ], width=4),
    ], className="mb-3"),
    
    # ── VARIANCE WATERFALL ───────────────────────────────────
    dbc.Row([
        dbc.Col([
            html.Div([
                html.H6("💧 Variance Breakdown by Plant (Waterfall)", 
                        className="section-title"),
                dcc.Graph(id='waterfall-chart', style={'height': '320px'})
            ], className="section-card")
        ])
    ], className="mb-3"),
    
    # ── DATA TABLE ───────────────────────────────────────────
    dbc.Row([
        dbc.Col([
            html.Div([
                html.H6("📋 Detailed Variance Report", className="section-title"),
                html.Div([
                    dbc.Button("📧 Generate Alert Emails",
                               id='email-btn',
                               color="danger",
                               size="sm",
                               className="me-2"),
                    dbc.Button("📥 Export Critical Records",
                               id='export-btn',
                               color="warning",
                               size="sm"),
                ], className="mb-3"),
                html.Div(id='data-table-container'),
            ], className="section-card")
        ])
    ], className="mb-3"),
    
    # ── EMAIL PREVIEW MODAL ──────────────────────────────────
    dbc.Modal([
        dbc.ModalHeader(
            html.Span("📧 Auto-Generated Alert Emails", 
                      style={'color': '#ffffff', 'fontWeight': 'bold'}),
            style={'backgroundColor': '#1a1f2e'}
        ),
        dbc.ModalBody([
            html.Div(id='email-content')
        ], style={'backgroundColor': '#1a1f2e', 'maxHeight': '70vh', 'overflowY': 'auto'}),
        dbc.ModalFooter([
            html.P("💡 Copy these emails and send via your email client",
                   style={'color': '#a0aec0', 'fontSize': '12px'}),
            dbc.Button("Close", id='close-email-modal', color="secondary", size="sm")
        ], style={'backgroundColor': '#1a1f2e'})
    ], id='email-modal', size='xl', is_open=False),

], fluid=True, style={'backgroundColor': '#0f1117', 'minHeight': '100vh', 'padding': '0'})


# ============================================================
# CALLBACKS - These make the dashboard interactive
# ============================================================

# ── Callback 1: Filter Data & Update All Visuals ─────────────
@app.callback(
    [Output('alert-banner',        'children'),
     Output('kpi-total',           'children'),
     Output('kpi-critical',        'children'),
     Output('kpi-warning',         'children'),
     Output('kpi-normal',          'children'),
     Output('kpi-cost',            'children'),
     Output('plant-heatmap',       'figure'),
     Output('status-pie',          'figure'),
     Output('tolerance-gauge',     'figure'),
     Output('trend-chart',         'figure'),
     Output('waterfall-chart',     'figure'),
     Output('top-batches-list',    'children'),
     Output('data-table-container','children')],
    [Input('plant-filter',   'value'),
     Input('period-filter',  'value'),
     Input('product-filter', 'value'),
     Input('status-filter',  'value')]
)
def update_dashboard(selected_plant, selected_period, selected_product, selected_status):
    
    # ── Apply Filters ─────────────────────────────────────
    filtered = df.copy()
    
    if selected_plant  != 'All':
        filtered = filtered[filtered['Plant']   == selected_plant]
    if selected_period != 'All':
        filtered = filtered[filtered['Period']  == selected_period]
    if selected_product != 'All':
        filtered = filtered[filtered['Product'] == selected_product]
    if selected_status != 'All':
        filtered = filtered[filtered['Total_Status'] == selected_status]
    
    kpis = calculate_kpis(filtered)
    
    # ── 1. Alert Banner ───────────────────────────────────
    critical_batches = filtered[filtered['Total_Status'] == 'CRITICAL']
    
    if len(critical_batches) > 0:
        alert_banner = html.Div([
            html.Span("🚨 "),
            html.Strong(f"{len(critical_batches)} CRITICAL VARIANCE(S) DETECTED"),
            html.Span(f" | Total Excess Cost: {format_currency(critical_batches['Total_Var_Amount'].sum())}"),
            html.Span(f" | Most Affected: {critical_batches.groupby('Plant')['Total_Var_Amount'].sum().idxmax()}"),
        ], className="alert-banner")
    else:
        alert_banner = html.Div([
            html.Span("✅ "),
            html.Strong("All variances within tolerance limits"),
            html.Span(" | No critical alerts for selected filters")
        ], style={'backgroundColor': '#1a4731', 'color': '#2ecc71',
                  'padding': '12px 20px', 'borderRadius': '8px',
                  'marginBottom': '15px', 'fontWeight': 'bold'})
    
    # ── 2. KPI Cards ──────────────────────────────────────
    kpi_total = html.Div([
        html.P(kpis['total_batches'], className="kpi-value", 
               style={'color': '#3498db'}),
        html.P("Total Batches", className="kpi-label")
    ], className="kpi-card total")
    
    kpi_critical = html.Div([
        html.P(kpis['critical_count'], className="kpi-value",
               style={'color': '#e74c3c'}),
        html.P("🔴 Critical Alerts", className="kpi-label")
    ], className="kpi-card critical")
    
    kpi_warning = html.Div([
        html.P(kpis['warning_count'], className="kpi-value",
               style={'color': '#f39c12'}),
        html.P("🟡 Warnings", className="kpi-label")
    ], className="kpi-card warning")
    
    kpi_normal = html.Div([
        html.P(kpis['normal_count'], className="kpi-value",
               style={'color': '#2ecc71'}),
        html.P("🟢 Normal", className="kpi-label")
    ], className="kpi-card normal")
    
    kpi_cost = html.Div([
        html.P(format_currency(kpis['total_excess_cost']),
               className="kpi-value", style={'color': '#e74c3c', 'fontSize': '28px'}),
        html.P("💰 Total Excess Cost (Critical Batches)", className="kpi-label")
    ], className="kpi-card critical")
    
    # ── 3. Plant Heatmap ──────────────────────────────────
    plant_summary = filtered.groupby('Plant').agg(
        Avg_Var=('Total_Var_Pct',   'mean'),
        Max_Var=('Total_Var_Pct',   'max'),
        Critical_Count=('Total_Status', lambda x: (x == 'CRITICAL').sum()),
        Total_Batches=('Batch_ID',  'count')
    ).reset_index()
    
    plant_summary['Short_Name'] = plant_summary['Plant'].str.split(' - ').str[0]
    
    # Color based on average variance vs tolerance
    bar_colors = []
    for _, row in plant_summary.iterrows():
        if abs(row['Avg_Var']) > TOLERANCES['Total']:
            bar_colors.append(COLORS['CRITICAL'])
        elif abs(row['Avg_Var']) > TOLERANCES['Total'] * 0.75:
            bar_colors.append(COLORS['WARNING'])
        else:
            bar_colors.append(COLORS['NORMAL'])
    
    heatmap_fig = go.Figure()
    heatmap_fig.add_trace(go.Bar(
        x=plant_summary['Short_Name'],
        y=plant_summary['Avg_Var'],
        marker_color=bar_colors,
        text=[f"Avg: {v:.1f}%<br>Critical: {c}" 
              for v, c in zip(plant_summary['Avg_Var'], 
                              plant_summary['Critical_Count'])],
        textposition='auto',
        hovertemplate=(
            "<b>%{x}</b><br>"
            "Avg Variance: %{y:.1f}%<br>"
            "<extra></extra>"
        )
    ))
    
    # Add tolerance line
    heatmap_fig.add_hline(
        y=TOLERANCES['Total'], 
        line_dash="dash", 
        line_color="#e74c3c",
        annotation_text=f"Upper Tolerance ({TOLERANCES['Total']}%)",
        annotation_position="top right"
    )
    heatmap_fig.add_hline(
        y=-TOLERANCES['Total'],
        line_dash="dash",
        line_color="#3498db",
        annotation_text=f"Lower Tolerance (-{TOLERANCES['Total']}%)"
    )
    
    heatmap_fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(26,31,46,0.8)',
        font_color='#ffffff',
        xaxis=dict(gridcolor='#2d3748'),
        yaxis=dict(gridcolor='#2d3748', 
                   title='Average Total Variance (%)'),
        margin=dict(l=40, r=40, t=20, b=40),
        showlegend=False
    )
    
    # ── 4. Status Pie Chart ───────────────────────────────
    status_counts = filtered['Total_Status'].value_counts()
    
    pie_fig = go.Figure(go.Pie(
        labels=status_counts.index,
        values=status_counts.values,
        marker=dict(colors=[
            COLORS.get(s, '#ffffff') for s in status_counts.index
        ]),
        hole=0.4,
        textinfo='label+percent+value',
        hovertemplate="<b>%{label}</b><br>Count: %{value}<br>%{percent}<extra></extra>"
    ))
    pie_fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        font_color='#ffffff',
        margin=dict(l=20, r=20, t=20, b=20),
        showlegend=True,
        legend=dict(orientation='h', y=-0.2)
    )
    
    # ── 5. Tolerance Gauge ────────────────────────────────
    avg_total_var = abs(filtered['Total_Var_Pct'].mean()) if len(filtered) > 0 else 0
    
    gauge_fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=round(avg_total_var, 1),
        delta={'reference': TOLERANCES['Total'], 
               'relative': False,
               'valueformat': '.1f',
               'suffix': '%'},
        number={'suffix': '%', 'font': {'color': '#ffffff', 'size': 28}},
        gauge={
            'axis': {'range': [0, 20], 'tickcolor': '#ffffff',
                     'tickfont': {'color': '#ffffff'}},
            'bar': {'color': '#3498db'},
            'steps': [
                {'range': [0,  TOLERANCES['Total'] * 0.75], 'color': '#1a4731'},
                {'range': [TOLERANCES['Total'] * 0.75, TOLERANCES['Total']], 'color': '#7d6608'},
                {'range': [TOLERANCES['Total'], 20],         'color': '#641e16'}
            ],
            'threshold': {
                'line': {'color': 'red', 'width': 3},
                'thickness': 0.75,
                'value': TOLERANCES['Total']
            }
        },
        title={'text': "Avg Total Variance", 'font': {'color': '#a0aec0', 'size': 13}}
    ))
    gauge_fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        font_color='#ffffff',
        margin=dict(l=30, r=30, t=30, b=30)
    )
    
    # ── 6. Trend Chart ────────────────────────────────────
    trend_data = df.groupby('Period').agg(
        Mat_Var=('Mat_Var_Pct',   'mean'),
        Lab_Var=('Lab_Var_Pct',   'mean'),
        Ovh_Var=('Ovh_Var_Pct',   'mean'),
        Total_Var=('Total_Var_Pct', 'mean')
    ).reset_index()
    
    trend_fig = go.Figure()
    
    for col, name, color in [
        ('Mat_Var',   'Material',  '#3498db'),
        ('Lab_Var',   'Labor',     '#2ecc71'),
        ('Ovh_Var',   'Overhead',  '#f39c12'),
        ('Total_Var', 'Total',     '#e74c3c')
    ]:
        trend_fig.add_trace(go.Scatter(
            x=trend_data['Period'],
            y=trend_data[col],
            name=name,
            line=dict(color=color, width=2),
            mode='lines+markers',
            marker=dict(size=6)
        ))
    
    # Add tolerance bands
    trend_fig.add_hrect(
        y0=-TOLERANCES['Total'], y1=TOLERANCES['Total'],
        fillcolor='rgba(46,204,113,0.05)',
        line_color='rgba(46,204,113,0.3)',
        annotation_text="Tolerance Zone",
        annotation_position="top right"
    )
    
    trend_fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(26,31,46,0.8)',
        font_color='#ffffff',
        xaxis=dict(gridcolor='#2d3748', tickangle=45),
        yaxis=dict(gridcolor='#2d3748', title='Variance (%)'),
        margin=dict(l=40, r=40, t=10, b=60),
        legend=dict(orientation='h', y=1.1, x=0),
        hovermode='x unified'
    )
    
    # ── 7. Waterfall Chart ────────────────────────────────
    plant_var = filtered.groupby('Plant').agg(
        Mat=('Mat_Var_Amount',  'sum'),
        Lab=('Lab_Var_Amount',  'sum'),
        Ovh=('Ovh_Var_Amount',  'sum')
    ).reset_index()
    
    waterfall_fig = go.Figure()
    
    colors_wf = ['#3498db', '#2ecc71', '#f39c12']
    labels_wf  = ['Material', 'Labor', 'Overhead']
    
    x_labels = []
    y_values = []
    bar_colors_wf = []
    
    for _, row in plant_var.iterrows():
        plant_short = row['Plant'].split(' - ')[0]
        for label, col, color in zip(labels_wf, ['Mat', 'Lab', 'Ovh'], colors_wf):
            x_labels.append(f"{plant_short}<br>{label}")
            y_values.append(row[col] / 1000)  # Convert to thousands
            bar_colors_wf.append(color)
    
    waterfall_fig.add_trace(go.Bar(
        x=x_labels,
        y=y_values,
        marker_color=[
            COLORS['CRITICAL'] if v > 0 else COLORS['NORMAL'] 
            for v in y_values
        ],
        text=[f"₹{v:.0f}K" for v in y_values],
        textposition='auto'
    ))
    
    waterfall_fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(26,31,46,0.8)',
        font_color='#ffffff',
        xaxis=dict(gridcolor='#2d3748'),
        yaxis=dict(gridcolor='#2d3748', title='Variance Amount (₹ Thousands)'),
        margin=dict(l=40, r=40, t=10, b=40),
        showlegend=False
    )
    
    # ── 8. Top Problematic Batches ────────────────────────
    top_critical = filtered[filtered['Total_Status'] == 'CRITICAL'].nlargest(
        5, 'Total_Var_Amount'
    )
    
    if len(top_critical) > 0:
        batch_list = []
        for _, row in top_critical.iterrows():
            batch_list.append(
                html.Div([
                    html.Div([
                        html.Span(f"📦 {row['Batch_ID']}", 
                                  style={'fontWeight': 'bold', 'fontSize': '13px'}),
                        html.Span(
                            f"+{row['Total_Var_Pct']:.1f}%",
                            style={'backgroundColor': '#e74c3c', 'color': 'white',
                                   'padding': '2px 8px', 'borderRadius': '10px',
                                   'fontSize': '11px', 'float': 'right'}
                        )
                    ]),
                    html.Div([
                        html.Small(f"🏭 {row['Plant'].split(' - ')[0]} | "
                                   f"📦 {row['Product']}",
                                   style={'color': '#a0aec0'}),
                    ]),
                    html.Div([
                        html.Small(
                            f"💰 Excess: {format_currency(row['Total_Var_Amount'])}",
                            style={'color': '#e74c3c'}
                        )
                    ]),
                    html.Hr(style={'borderColor': '#2d3748', 'margin': '8px 0'})
                ], style={'marginBottom': '5px'})
            )
        top_batches = html.Div(batch_list)
    else:
        top_batches = html.Div([
            html.P("✅ No critical batches found",
                   style={'color': '#2ecc71', 'textAlign': 'center',
                          'marginTop': '50px'})
        ])
    
    # ── 9. Data Table ─────────────────────────────────────
    table_df = filtered[[
        'Batch_ID', 'Period', 'Plant', 'Product',
        'Planned_Total', 'Actual_Total', 'Total_Var_Amount',
        'Mat_Var_Pct', 'Lab_Var_Pct', 'Ovh_Var_Pct', 'Total_Var_Pct',
        'Total_Status', 'Mat_Root_Cause'
    ]].copy()
    
    table_df.columns = [
        'Batch ID', 'Period', 'Plant', 'Product',
        'Planned (₹)', 'Actual (₹)', 'Variance (₹)',
        'Mat Var%', 'Lab Var%', 'Ovh Var%', 'Total Var%',
        'Status', 'Root Cause (Material)'
    ]
    
    # Format currency columns
    for col in ['Planned (₹)', 'Actual (₹)', 'Variance (₹)']:
        table_df[col] = table_df[col].apply(lambda x: f"₹{x:,.0f}")
    
    for col in ['Mat Var%', 'Lab Var%', 'Ovh Var%', 'Total Var%']:
        table_df[col] = table_df[col].apply(lambda x: f"{x:+.1f}%")
    
    data_table = dash_table.DataTable(
        data=table_df.to_dict('records'),
        columns=[{'name': col, 'id': col} for col in table_df.columns],
        page_size=10,
        sort_action='native',
        filter_action='native',
        style_table={
            'overflowX': 'auto',
            'backgroundColor': '#1a1f2e'
        },
        style_header={
            'backgroundColor': '#2d3748',
            'color': '#3498db',
            'fontWeight': 'bold',
            'fontSize': '12px',
            'textAlign': 'center'
        },
        style_cell={
            'backgroundColor': '#1a1f2e',
            'color': '#ffffff',
            'fontSize': '12px',
            'textAlign': 'center',
            'padding': '8px',
            'maxWidth': '150px',
            'overflow': 'hidden',
            'textOverflow': 'ellipsis',
        },
        style_data_conditional=[
            {
                'if': {'filter_query': '{Status} = CRITICAL'},
                'backgroundColor': 'rgba(231,76,60,0.15)',
                'color': '#e74c3c',
                'fontWeight': 'bold'
            },
            {
                'if': {'filter_query': '{Status} = WARNING'},
                'backgroundColor': 'rgba(243,156,18,0.15)',
                'color': '#f39c12'
            },
            {
                'if': {'filter_query': '{Status} = NORMAL'},
                'backgroundColor': 'rgba(46,204,113,0.10)',
                'color': '#2ecc71'
            }
        ],
        tooltip_data=[
            {col: {'value': str(row[col]), 'type': 'markdown'}
             for col in table_df.columns}
            for row in table_df.to_dict('records')
        ],
        tooltip_duration=None
    )
    
    return (alert_banner, kpi_total, kpi_critical, kpi_warning,
            kpi_normal, kpi_cost, heatmap_fig, pie_fig,
            gauge_fig, trend_fig, waterfall_fig,
            top_batches, data_table)


# ── Callback 2: Email Modal ───────────────────────────────────
@app.callback(
    [Output('email-modal',   'is_open'),
     Output('email-content', 'children')],
    [Input('email-btn',          'n_clicks'),
     Input('close-email-modal',  'n_clicks')],
    [State('plant-filter',  'value'),
     State('period-filter', 'value'),
     State('email-modal',   'is_open')]
)
def toggle_email_modal(open_clicks, close_clicks, plant, period, is_open):
    from dash import ctx
    
    if not ctx.triggered:
        return False, []
    
    trigger = ctx.triggered[0]['prop_id']
    
    if 'close-email-modal' in trigger:
        return False, []
    
    if 'email-btn' in trigger and open_clicks:
        # Get critical variances
        critical_df = df[df['Total_Status'] == 'CRITICAL'].copy()
        
        if plant != 'All':
            critical_df = critical_df[critical_df['Plant'] == plant]
        if period != 'All':
            critical_df = critical_df[critical_df['Period'] == period]
        
        if len(critical_df) == 0:
            return True, [
                html.P("✅ No critical variances found for selected filters.",
                       style={'color': '#2ecc71', 'textAlign': 'center', 
                              'padding': '30px'})
            ]
        
        # Generate email for each responsible person
        email_components = generate_email_previews(critical_df)
        return True, email_components
    
    return False, []


def generate_email_previews(critical_df):
    """Generate email preview components for critical variances"""
    
    today = datetime.now().strftime("%d %B %Y")
    emails = []
    
    # Group by plant for Plant Manager summary
    for plant, plant_data in critical_df.groupby('Plant'):
        plant_short = plant.split(' - ')[0]
        total_excess = plant_data['Total_Var_Amount'].sum()
        batch_count  = len(plant_data)
        worst_batch  = plant_data.nlargest(1, 'Total_Var_Amount').iloc[0]
        
        # Build variance table rows
        table_rows = []
        for _, row in plant_data.head(5).iterrows():
            table_rows.append(
                html.Tr([
                    html.Td(row['Batch_ID'],
                            style={'padding': '6px 10px', 
                                   'borderBottom': '1px solid #eee'}),
                    html.Td(row['Product'],
                            style={'padding': '6px 10px',
                                   'borderBottom': '1px solid #eee'}),
                    html.Td(f"₹{row['Planned_Total']:,.0f}",
                            style={'padding': '6px 10px',
                                   'borderBottom': '1px solid #eee',
                                   'textAlign': 'right'}),
                    html.Td(f"₹{row['Actual_Total']:,.0f}",
                            style={'padding': '6px 10px',
                                   'borderBottom': '1px solid #eee',
                                   'textAlign': 'right'}),
                    html.Td(f"+{row['Total_Var_Pct']:.1f}%",
                            style={'padding': '6px 10px',
                                   'borderBottom': '1px solid #eee',
                                   'color': '#c0392b', 'fontWeight': 'bold',
                                   'textAlign': 'center'}),
                    html.Td(row['Mat_Root_Cause'],
                            style={'padding': '6px 10px',
                                   'borderBottom': '1px solid #eee',
                                   'fontSize': '11px'})
                ])
            )
        
        email_card = html.Div([
            
            # Email metadata bar
            html.Div([
                html.Div([
                    html.Strong("FROM: "),
                    "variance.monitor@abcmfg.com"
                ], style={'marginBottom': '4px'}),
                html.Div([
                    html.Strong("TO: "),
                    f"plant.manager.{plant_short.lower()}@abcmfg.com"
                ], style={'marginBottom': '4px'}),
                html.Div([
                    html.Strong("CC: "),
                    "cost.controller@abcmfg.com; cfo@abcmfg.com"
                ], style={'marginBottom': '4px'}),
                html.Div([
                    html.Strong("DATE: "), today
                ], style={'marginBottom': '4px'}),
                html.Div([
                    html.Strong("SUBJECT: "),
                    html.Span(
                        f"🚨 CRITICAL: Abnormal Variance Alert | {plant} | "
                        f"{batch_count} Batch(es) Affected",
                        style={'color': '#c0392b', 'fontWeight': 'bold'}
                    )
                ]),
            ], style={'backgroundColor': '#f8f9fa', 'padding': '15px',
                      'borderRadius': '6px', 'marginBottom': '20px',
                      'fontSize': '13px', 'border': '1px solid #dee2e6'}),
            
            # Email Body
            html.Div([
                # Header Banner
                html.Div([
                    html.Span("🏭 ABC MANUFACTURING LTD.",
                              style={'display': 'block', 'fontSize': '18px',
                                     'fontWeight': 'bold'}),
                    html.Span("VARIANCE MONITORING SYSTEM — CRITICAL ALERT",
                              style={'fontSize': '13px', 'opacity': '0.9'})
                ], style={'backgroundColor': '#1a237e', 'color': 'white',
                          'padding': '18px 25px', 'borderRadius': '6px 6px 0 0',
                          'marginBottom': '0'}),
                
                html.Div([
                    # Greeting
                    html.P(f"Dear Plant Manager ({plant}),",
                           style={'fontWeight': 'bold', 'marginBottom': '10px'}),
                    html.P(
                        "Our automated variance monitoring system has detected CRITICAL "
                        "cost variances exceeding predefined tolerance limits. "
                        "Immediate review and corrective action is required.",
                        style={'color': '#555', 'lineHeight': '1.7'}
                    ),
                    
                    # Alert Summary Box
                    html.Div([
                        html.Table([
                            html.Tr([
                                html.Td("📍 Plant",
                                        style={'padding': '5px 15px 5px 0',
                                               'fontWeight': 'bold', 'width': '180px'}),
                                html.Td(plant)
                            ]),
                            html.Tr([
                                html.Td("📅 Alert Date",
                                        style={'padding': '5px 15px 5px 0',
                                               'fontWeight': 'bold'}),
                                html.Td(today)
                            ]),
                            html.Tr([
                                html.Td("⚠️ Batches Affected",
                                        style={'padding': '5px 15px 5px 0',
                                               'fontWeight': 'bold'}),
                                html.Td(str(batch_count))
                            ]),
                            html.Tr([
                                html.Td("💰 Total Excess Cost",
                                        style={'padding': '5px 15px 5px 0',
                                               'fontWeight': 'bold'}),
                                html.Td(f"₹{total_excess:,.0f}",
                                        style={'color': '#c0392b', 'fontWeight': 'bold'})
                            ]),
                            html.Tr([
                                html.Td("📊 Worst Variance",
                                        style={'padding': '5px 15px 5px 0',
                                               'fontWeight': 'bold'}),
                                html.Td(f"{worst_batch['Total_Var_Pct']:+.1f}% "
                                        f"(Batch: {worst_batch['Batch_ID']})",
                                        style={'color': '#c0392b', 'fontWeight': 'bold'})
                            ]),
                        ], style={'width': '100%'})
                    ], style={'backgroundColor': '#fff3cd', 'border': '1px solid #ffc107',
                              'borderRadius': '6px', 'padding': '15px',
                              'marginBottom': '20px'}),
                    
                    # Detailed Variance Table
                    html.H4("📋 Variance Details",
                            style={'color': '#1a237e', 'borderBottom': '2px solid #1a237e',
                                   'paddingBottom': '5px', 'marginBottom': '10px'}),
                    
                    html.Table([
                        html.Thead([
                            html.Tr([
                                html.Th(col, style={
                                    'backgroundColor': '#1a237e', 'color': 'white',
                                    'padding': '8px 10px', 'textAlign': 'center',
                                    'fontSize': '12px'
                                })
                                for col in ['Batch ID', 'Product', 'Planned (₹)',
                                            'Actual (₹)', 'Variance %', 'Root Cause']
                            ])
                        ]),
                        html.Tbody(table_rows)
                    ], style={'width': '100%', 'borderCollapse': 'collapse',
                              'border': '1px solid #dee2e6', 'marginBottom': '20px',
                              'fontSize': '13px'}),
                    
                    # Action Required
                    html.H4("🎯 Action Required",
                            style={'color': '#c0392b', 'borderBottom': '2px solid #c0392b',
                                   'paddingBottom': '5px', 'marginBottom': '10px'}),
                    
                    html.Ol([
                        html.Li("Investigate root causes for all highlighted batches",
                                style={'marginBottom': '5px', 'lineHeight': '1.6'}),
                        html.Li("Submit variance analysis report within 48 hours",
                                style={'marginBottom': '5px', 'lineHeight': '1.6'}),
                        html.Li("Coordinate with Procurement team for material variances",
                                style={'marginBottom': '5px', 'lineHeight': '1.6'}),
                        html.Li("Implement corrective actions and update system",
                                style={'marginBottom': '5px', 'lineHeight': '1.6'}),
                        html.Li("Respond to this email confirming acknowledgment",
                                style={'marginBottom': '5px', 'lineHeight': '1.6'}),
                    ], style={'color': '#333', 'lineHeight': '1.8',
                              'paddingLeft': '20px'}),
                    
                    # Tolerance Reference
                    html.Div([
                        html.Strong("📏 Tolerance Reference: "),
                        html.Span(f"Material: ±{TOLERANCES['Material']}% | "
                                  f"Labor: ±{TOLERANCES['Labor']}% | "
                                  f"Overhead: ±{TOLERANCES['Overhead']}% | "
                                  f"Total: ±{TOLERANCES['Total']}%")
                    ], style={'backgroundColor': '#e8f4f8',
                              'border': '1px solid #3498db',
                              'borderRadius': '6px', 'padding': '10px',
                              'marginTop': '15px', 'marginBottom': '20px',
                              'fontSize': '12px', 'color': '#333'}),
                    
                    # Signature
                    html.Hr(style={'borderColor': '#dee2e6'}),
                    html.P([
                        html.Strong("Variance Monitoring System"), html.Br(),
                        "ABC Manufacturing Ltd.", html.Br(),
                        html.Small("⚡ Auto-generated | Do not reply directly to this email",
                                   style={'color': '#999'})
                    ], style={'color': '#555', 'fontSize': '12px', 'marginTop': '10px'}),
                    
                ], style={'padding': '25px', 'backgroundColor': '#ffffff',
                          'border': '1px solid #dee2e6',
                          'borderRadius': '0 0 6px 6px'})
            ]),
            
        ], style={'backgroundColor': '#ffffff', 'borderRadius': '8px',
                  'marginBottom': '30px',
                  'boxShadow': '0 4px 15px rgba(0,0,0,0.3)'})
        
        emails.append(email_card)
    
    return emails


# ============================================================
# RUN THE APP
# ============================================================
if __name__ == '__main__':
    print("\n" + "="*50)
    print("🚀 Starting Variance Dashboard...")
    print("="*50)
    print("📊 Open browser and go to: http://127.0.0.1:8050")
    print("🛑 Press CTRL+C to stop")
    print("="*50 + "\n")
    app.run(debug=True, host='0.0.0.0', port=8050)
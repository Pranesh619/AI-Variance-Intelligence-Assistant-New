#!/bin/bash
clear
echo "=============================================="
echo "  🏭 ABC Manufacturing - Variance Dashboard  "
echo "=============================================="
echo ""
echo "📦 Installing packages..."
pip install dash dash-bootstrap-components plotly pandas numpy openpyxl -q
echo "✅ Packages ready!"
echo ""
mkdir -p data
if [ ! -f "data/variance_data.csv" ]; then
    echo "📊 Creating data..."
    python data_generator.py
else
    echo "✅ Data exists!"
fi
echo ""
echo "🌐 Starting Dashboard..."
echo "=============================================="
python app.py

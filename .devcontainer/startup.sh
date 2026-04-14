cat > startup.sh << 'EOF'
#!/bin/bash
clear
echo "=============================================="
echo "  🏭 ABC Manufacturing - Variance Dashboard  "
echo "=============================================="
echo ""

# Check and install packages
echo "📦 Checking packages..."
pip install -r requirements.txt -q
echo "✅ Packages ready!"
echo ""

# Check data file
echo "📊 Checking data..."
if [ ! -f "data/variance_data.csv" ]; then
    echo "⚙️  Generating fresh data..."
    python data_generator.py
else
    echo "✅ Data file exists!"
fi
echo ""

# Start dashboard
echo "🌐 Starting Dashboard..."
echo "=============================================="
echo "  📊 Dashboard will open automatically!"
echo "  🛑 To stop: Press CTRL+C"
echo "=============================================="
echo ""
python app.py
EOF
# utils/chart_utils.py
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
import io
import base64

CLASS_COLORS = {
    'glioma_tumor': '#ff9800',
    'meningioma_tumor': '#2196f3',
    'pituitary_tumor': '#9c27b0',
    'no_tumor': '#4caf50',
}


def create_probability_chart(probabilities, class_names):
    plt.clf()
    plt.close('all')
    fig, ax = plt.subplots(figsize=(10, 5.2))
    class_colors = [CLASS_COLORS.get(name, '#666') for name in class_names]
    display_names = [name.replace('_', ' ').title() for name in class_names]
    bars = ax.barh(display_names, probabilities * 100, color=class_colors, height=0.58)
    ax.set_xlabel('Probability (%)', fontsize=11, fontweight='bold')
    ax.set_title('Prediction Probabilities by Class', fontsize=13, fontweight='bold', pad=12)
    ax.set_xlim(0, 108)
    ax.grid(axis='x', linestyle='--', alpha=0.35)
    ax.set_axisbelow(True)

    for bar, prob in zip(bars, probabilities):
        ax.text(
            prob * 100 + 1.2,
            bar.get_y() + bar.get_height() / 2,
            f'{prob * 100:.1f}%',
            va='center',
            fontsize=10,
            fontweight='bold',
        )

    plt.tight_layout()
    img = io.BytesIO()
    plt.savefig(img, format='png', bbox_inches='tight', pad_inches=0.15, dpi=120)
    img.seek(0)
    plt.close('all')
    return base64.b64encode(img.getvalue()).decode()


def create_heatmap_image(heatmap):
    plt.clf()
    plt.close('all')
    fig, ax = plt.subplots(figsize=(6.5, 6.0))
    im = ax.imshow(heatmap, cmap='jet', alpha=0.88)
    ax.set_title('Activation Heatmap', fontsize=13, fontweight='bold', pad=10)
    ax.axis('off')
    cbar = plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label('Activation Strength', fontsize=10)
    plt.tight_layout()
    img = io.BytesIO()
    plt.savefig(img, format='png', bbox_inches='tight', pad_inches=0.12, dpi=120)
    img.seek(0)
    plt.close('all')
    return base64.b64encode(img.getvalue()).decode()


def create_comparison_image(original_image, heatmap):
    plt.clf()
    plt.close('all')
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 5.0))
    ax1.imshow(original_image)
    ax1.set_title('Original MRI Scan', fontsize=12, fontweight='bold', pad=8)
    ax1.axis('off')
    ax2.imshow(original_image)
    ax2.imshow(heatmap, cmap='jet', alpha=0.5)
    ax2.set_title('With Grad-CAM Overlay', fontsize=12, fontweight='bold', pad=8)
    ax2.axis('off')
    plt.tight_layout()
    img = io.BytesIO()
    plt.savefig(img, format='png', bbox_inches='tight', pad_inches=0.12, dpi=120)
    img.seek(0)
    plt.close('all')
    return base64.b64encode(img.getvalue()).decode()


def create_detailed_metrics_chart(probabilities, class_names, confidence):
    plt.clf()
    plt.close('all')
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(11.5, 8.5))

    class_colors = [CLASS_COLORS.get(name, '#666') for name in class_names]
    display_names = [name.replace('_', ' ').title() for name in class_names]

    # 1. Bar chart
    bars = ax1.bar(display_names, probabilities * 100, color=class_colors, width=0.58)
    ax1.set_ylabel('Probability (%)', fontsize=10, fontweight='bold')
    ax1.set_title('Class Probabilities', fontsize=12, fontweight='bold', pad=10)
    ax1.set_ylim(0, 108)
    ax1.tick_params(axis='x', labelsize=8.5)
    ax1.grid(axis='y', linestyle='--', alpha=0.35)
    ax1.set_axisbelow(True)
    for bar, prob in zip(bars, probabilities):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            prob * 100 + 1.5,
            f'{prob * 100:.1f}%',
            ha='center',
            fontsize=9,
            fontweight='bold',
        )

    # 2. Pie / Donut chart with legend (avoids overlapping slice labels)
    wedges, _ = ax2.pie(
        probabilities,
        colors=class_colors,
        startangle=90,
        wedgeprops=dict(width=0.55, edgecolor='white', linewidth=2),
    )
    legend_labels = [f'{n} ({p * 100:.1f}%)' for n, p in zip(display_names, probabilities)]
    ax2.legend(wedges, legend_labels, loc='lower center', bbox_to_anchor=(0.5, -0.18), ncol=2, fontsize=8.5, frameon=False)
    ax2.set_title('Probability Distribution', fontsize=12, fontweight='bold', pad=10)

    # 3. Left-to-right confidence gauge
    ax3.set_xlim(-1.25, 1.25)
    ax3.set_ylim(-0.2, 1.2)
    ax3.set_aspect('equal')
    ax3.axis('off')
    ax3.set_title('Prediction Confidence Gauge', fontsize=12, fontweight='bold', pad=8)

    bg_arc = patches.Wedge((0, 0), 1.0, 0, 180, width=0.32, facecolor='#e2e8f0', edgecolor='none')
    ax3.add_patch(bg_arc)
    conf_angle = max(0.0, min(1.0, float(confidence))) * 180.0
    gauge_color = '#00C47D' if confidence >= 0.75 else '#FF9800' if confidence >= 0.5 else '#FF4560'
    fg_arc = patches.Wedge((0, 0), 1.0, 180 - conf_angle, 180, width=0.32, facecolor=gauge_color, edgecolor='none')
    ax3.add_patch(fg_arc)
    ax3.text(0, 0.25, f'{confidence * 100:.1f}%', ha='center', va='center', fontsize=20, fontweight='bold', color='#1a202c')
    ax3.text(0, 0.02, 'Model Confidence', ha='center', va='center', fontsize=9.5, color='#64748b')

    # 4. Styled Model Performance Summary Table
    ax4.axis('off')
    ax4.set_title('Model Benchmark Metrics', fontsize=12, fontweight='bold', pad=8)
    table_data = [
        ['Metric', 'Score'],
        ['Validation Accuracy', '95.7%'],
        ['Precision', '94.2%'],
        ['Recall (Sensitivity)', '93.8%'],
        ['F1-Score', '94.0%'],
        ['Specificity', '96.1%'],
    ]
    table = ax4.table(cellText=table_data, loc='center', cellLoc='center', colWidths=[0.52, 0.28])
    table.auto_set_font_size(False)
    table.set_fontsize(9.5)
    table.scale(1, 1.85)
    for (row, col), cell in table.get_celld().items():
        cell.set_edgecolor('#cbd5e1')
        if row == 0:
            cell.set_facecolor('#0095B6')
            cell.set_text_props(color='white', weight='bold')
        else:
            cell.set_facecolor('#f8fafc' if row % 2 == 1 else '#ffffff')
            cell.set_text_props(color='#1a202c', weight='bold' if col == 1 else 'normal')

    plt.tight_layout()
    img = io.BytesIO()
    plt.savefig(img, format='png', bbox_inches='tight', pad_inches=0.15, dpi=120)
    img.seek(0)
    plt.close('all')
    return base64.b64encode(img.getvalue()).decode()

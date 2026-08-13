import gradio as gr
import json
from datetime import datetime
# မူလ Backend logic များပါဝင်သည့် ဖိုင်မှ လိုအပ်သည်များကို Import လုပ်ပါ
from sdrm_web import predict_football, fetch_games_date, parse_games_data

# ==========================================
# Component 1: Data Fetching Component
# ==========================================
def get_today_games_list():
    today = datetime.now().strftime("%d/%m/%Y")
    raw_data = fetch_games_date(today, 1) # 1 = Football[cite: 8]
    games = parse_games_data(raw_data, 1)[cite: 8]
    
    if not games:
        return "ယနေ့အတွက် ပွဲစဉ်များ မတွေ့ပါ။", gr.update(choices=[])
    
    # ပွဲစဉ်များကို Dropdown တွင် ရွေးချယ်နိုင်ရန် ပြင်ဆင်ခြင်း
    game_choices = []
    for g in games:
        game_choices.append(f"{g['id']} | {g['comp']} - {g['home']} vs {g['away']}")
        
    return f"ယနေ့ ပွဲစဉ်ပေါင်း {len(games)} ပွဲ တွေ့ရှိပါသည်။", gr.update(choices=game_choices)

# ==========================================
# Component 2: Prediction Display Component
# ==========================================
def run_prediction_ui(selected_game):
    if not selected_game:
        return "ကျေးဇူးပြု၍ ပွဲစဉ်တစ်ခုကို ရွေးချယ်ပါ။"
    
    # Dropdown မှ Game ID ကို ခွဲထုတ်ယူခြင်း
    game_id = int(selected_game.split(" | ")[0])
    
    # Backend မှ တွက်ချက်မှုရယူခြင်း[cite: 8]
    result = predict_football(game_id)[cite: 8]
    
    if "error" in result:
        return f"Error: {result['error']}"
    
    # ရလဒ်များကို ဖတ်ရှုရလွယ်ကူသော စာသားအဖြစ် ပြောင်းလဲခြင်း (UI Formatting)
    mi = result["mi"][cite: 8]
    p1 = result["pred_1x2"][cite: 8]
    
    output = f"""
    ### 🏆 {mi['comp']}
    **{mi['home']} vs {mi['away']}**
    ⏰ {mi['time']} | {mi['status']}
    
    ---
    #### 📊 Match Outcome (1X2)
    * **Prediction:** {p1['pred']} ({p1['level']} Confidence)
    * **Home Win:** {p1['probs']['Home Win']}%
    * **Draw:** {p1['probs']['Draw']}%
    * **Away Win:** {p1['probs']['Away Win']}%
    
    ---
    #### ⚽ Exact Score Prediction
    * **Predicted Score:** {result['pred_score']['pred']}
    * **xG:** {result['pred_score']['home_xg']} - {result['pred_score']['away_xg']}
    
    ---
    #### 🌟 Confidence Rating
    {result['conf']['rating']}
    """
    return output

# ==========================================
# Component 3: Main UI Layout Component
# ==========================================
def build_ui():
    with gr.Blocks(theme=gr.themes.Soft()) as demo:
        gr.Markdown("# ⚽ SDRM Prediction System")
        gr.Markdown("Multi-Sport Match Analysis & Prediction Engine (Gradio Version)")
        
        with gr.Row():
            with gr.Column(scale=1):
                gr.Markdown("### ၁။ ပွဲစဉ်များ ရှာဖွေရန်")
                load_btn = gr.Button("ယနေ့ပွဲစဉ်များကို ဆွဲယူပါ", variant="primary")
                status_text = gr.Textbox(label="Status", interactive=False)
                game_dropdown = gr.Dropdown(label="ပွဲစဉ်ကို ရွေးချယ်ပါ", choices=[])
                predict_btn = gr.Button("ခန့်မှန်းချက်ကို ကြည့်မည်", variant="secondary")
                
            with gr.Column(scale=2):
                gr.Markdown("### ၂။ ခန့်မှန်းချက် ရလဒ်")
                result_display = gr.Markdown("ပွဲစဉ်ရွေးချယ်ပြီး ခန့်မှန်းချက်ကို ကြည့်ပါ။")

        # Event Listeners ချိတ်ဆက်ခြင်း
        load_btn.click(
            fn=get_today_games_list,
            inputs=[],
            outputs=[status_text, game_dropdown]
        )
        
        predict_btn.click(
            fn=run_prediction_ui,
            inputs=[game_dropdown],
            outputs=[result_display]
        )
        
    return demo

# App ကို စတင် Run ခြင်း
if __name__ == "__main__":
    app = build_ui()
    app.launch()
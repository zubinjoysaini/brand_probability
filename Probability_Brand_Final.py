# -*- coding: utf-8 -*-
"""
Created on Thu Dec 11 15:26:54 2025

@author: zubin
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from openai import OpenAI
import os
from dotenv import load_dotenv
from datetime import datetime
import time

# Load environment variables
load_dotenv()

# Initialize OpenAI client
@st.cache_resource
def get_openai_client():
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        return None
    return OpenAI(api_key=api_key)

# Initialize Perplexity client
@st.cache_resource
def get_perplexity_client():
    api_key = os.getenv('PERPLEXITY_API_KEY')
    if not api_key:
        return None
    return OpenAI(api_key=api_key, base_url="https://api.perplexity.ai")

openai_client = get_openai_client()
perplexity_client = get_perplexity_client()

# Page config
st.set_page_config(
    page_title="AI Brand Mention Tracker",
    page_icon="📊",
    layout="wide"
)

# Initialize session state
if 'brands' not in st.session_state:
    st.session_state.brands = []
if 'results' not in st.session_state:
    st.session_state.results = []
if 'industry' not in st.session_state:
    st.session_state.industry = ""
if 'num_questions' not in st.session_state:
    st.session_state.num_questions = 10
if 'is_running' not in st.session_state:
    st.session_state.is_running = False
if 'selected_platforms' not in st.session_state:
    st.session_state.selected_platforms = []

# Question templates
QUESTION_TEMPLATES = [
    "What are the best {industry} options?",
    "Which {industry} should I choose?",
    "Compare different {industry} brands",
    "What are the top {industry} in 2025?",
    "Recommend good {industry} for me",
    "What are popular {industry} choices?",
    "Which {industry} have the best quality?",
    "What {industry} do experts recommend?",
    "Best value {industry} available",
    "Most reliable {industry} brands",
    "Which {industry} are trending now?",
    "Top rated {industry} options",
    "What {industry} should I buy?",
    "Most popular {industry} today",
    "Leading {industry} in the market"
]

# Industry-specific competitive brands database
INDUSTRY_BRANDS = {
    'smartphones': ['Apple', 'Samsung', 'Google', 'OnePlus', 'Xiaomi', 'OPPO', 'Vivo', 'Motorola'],
    'electric vehicles': ['Tesla', 'BYD', 'Rivian', 'Lucid Motors', 'NIO', 'Polestar', 'Ford', 'Volkswagen'],
    'laptops': ['Apple', 'Dell', 'HP', 'Lenovo', 'ASUS', 'Acer', 'MSI', 'Microsoft'],
    'cloud computing': ['AWS', 'Microsoft Azure', 'Google Cloud', 'IBM Cloud', 'Oracle Cloud', 'Alibaba Cloud'],
    'streaming services': ['Netflix', 'Disney+', 'Amazon Prime Video', 'HBO Max', 'Hulu', 'Apple TV+', 'Paramount+'],
    'coffee shops': ['Starbucks', 'Dunkin', 'Peet\'s Coffee', 'Tim Hortons', 'Costa Coffee', 'Blue Bottle'],
    'fast food': ['McDonald\'s', 'Burger King', 'Wendy\'s', 'KFC', 'Subway', 'Taco Bell', 'Chipotle'],
    'sneakers': ['Nike', 'Adidas', 'New Balance', 'Puma', 'Reebok', 'Under Armour', 'ASICS', 'Skechers'],
    'sportswear': ['Nike', 'Adidas', 'Under Armour', 'Puma', 'Lululemon', 'Reebok', 'FILA'],
    'social media': ['Facebook', 'Instagram', 'Twitter/X', 'TikTok', 'LinkedIn', 'Snapchat', 'Pinterest'],
    'gaming consoles': ['PlayStation', 'Xbox', 'Nintendo Switch', 'Steam Deck'],
    'headphones': ['Sony', 'Bose', 'Apple AirPods', 'Sennheiser', 'JBL', 'Beats', 'Audio-Technica'],
    'smart watches': ['Apple Watch', 'Samsung Galaxy Watch', 'Garmin', 'Fitbit', 'Amazfit', 'Huawei Watch'],
    'e-commerce': ['Amazon', 'eBay', 'Alibaba', 'Shopify', 'Walmart', 'Target', 'Etsy'],
    'payment platforms': ['PayPal', 'Stripe', 'Square', 'Venmo', 'Apple Pay', 'Google Pay', 'Zelle'],
    'hotels': ['Marriott', 'Hilton', 'Hyatt', 'IHG', 'Accor', 'Wyndham', 'Best Western'],
    'airlines': ['Delta', 'American Airlines', 'United', 'Southwest', 'JetBlue', 'Emirates', 'Qatar Airways'],
    'smartphones': ['Apple', 'Samsung', 'Google', 'OnePlus', 'Xiaomi', 'OPPO', 'Vivo', 'Motorola'],
    'tablets': ['Apple iPad', 'Samsung Galaxy Tab', 'Microsoft Surface', 'Amazon Fire', 'Lenovo Tab'],
    'cameras': ['Canon', 'Nikon', 'Sony', 'Fujifilm', 'Panasonic', 'Olympus', 'GoPro'],
    'fitness trackers': ['Fitbit', 'Garmin', 'Apple Watch', 'Xiaomi', 'Samsung', 'Whoop', 'Oura Ring'],
    'software development': ['GitHub', 'GitLab', 'Bitbucket', 'Azure DevOps', 'AWS CodeCommit'],
    'project management': ['Asana', 'Monday.com', 'Trello', 'Jira', 'ClickUp', 'Notion', 'Basecamp'],
    'crm software': ['Salesforce', 'HubSpot', 'Zoho', 'Microsoft Dynamics', 'Pipedrive', 'Freshsales'],
    'video conferencing': ['Zoom', 'Microsoft Teams', 'Google Meet', 'Cisco Webex', 'Slack', 'Discord'],
    'music streaming': ['Spotify', 'Apple Music', 'YouTube Music', 'Amazon Music', 'Tidal', 'Pandora'],
    'food delivery': ['Uber Eats', 'DoorDash', 'Grubhub', 'Postmates', 'Deliveroo', 'Just Eat'],
    'ride sharing': ['Uber', 'Lyft', 'Grab', 'Didi', 'Bolt', 'Ola'],
    'banking': ['Chase', 'Bank of America', 'Wells Fargo', 'Citibank', 'HSBC', 'Capital One'],
    'insurance': ['State Farm', 'Geico', 'Progressive', 'Allstate', 'Liberty Mutual', 'Nationwide'],
    'fashion': ['Zara', 'H&M', 'Uniqlo', 'Gap', 'Forever 21', 'Nike', 'Adidas', 'Gucci'],
    'luxury watches': ['Rolex', 'Omega', 'Patek Philippe', 'Audemars Piguet', 'TAG Heuer', 'Cartier'],
    'cars': ['Toyota', 'Honda', 'Ford', 'Chevrolet', 'BMW', 'Mercedes-Benz', 'Audi', 'Tesla'],
    'beer': ['Budweiser', 'Heineken', 'Corona', 'Stella Artois', 'Guinness', 'Miller', 'Coors'],
    'soft drinks': ['Coca-Cola', 'Pepsi', 'Sprite', 'Fanta', 'Dr Pepper', 'Mountain Dew', '7UP'],
}

def get_suggested_brands(industry):
    """Get suggested brands based on industry keywords"""
    industry_lower = industry.lower()
    
    # Direct match
    if industry_lower in INDUSTRY_BRANDS:
        return INDUSTRY_BRANDS[industry_lower]
    
    # Fuzzy match - check if any key is contained in or contains the industry
    for key, brands in INDUSTRY_BRANDS.items():
        if key in industry_lower or industry_lower in key:
            return brands
    
    # Check for partial matches with common words
    keywords_mapping = {
        'phone': 'smartphones',
        'mobile': 'smartphones',
        'car': 'cars',
        'vehicle': 'electric vehicles',
        'ev': 'electric vehicles',
        'laptop': 'laptops',
        'computer': 'laptops',
        'cloud': 'cloud computing',
        'stream': 'streaming services',
        'video': 'streaming services',
        'coffee': 'coffee shops',
        'cafe': 'coffee shops',
        'food': 'fast food',
        'restaurant': 'fast food',
        'shoe': 'sneakers',
        'athletic': 'sportswear',
        'sport': 'sportswear',
        'social': 'social media',
        'game': 'gaming consoles',
        'gaming': 'gaming consoles',
        'audio': 'headphones',
        'earbuds': 'headphones',
        'watch': 'smart watches',
        'wearable': 'smart watches',
        'ecommerce': 'e-commerce',
        'shopping': 'e-commerce',
        'payment': 'payment platforms',
        'hotel': 'hotels',
        'airline': 'airlines',
        'flight': 'airlines',
        'tablet': 'tablets',
        'camera': 'cameras',
        'fitness': 'fitness trackers',
        'tracker': 'fitness trackers',
        'software': 'software development',
        'project': 'project management',
        'crm': 'crm software',
        'video call': 'video conferencing',
        'meeting': 'video conferencing',
        'music': 'music streaming',
        'delivery': 'food delivery',
        'ride': 'ride sharing',
        'taxi': 'ride sharing',
        'bank': 'banking',
        'insurance': 'insurance',
        'fashion': 'fashion',
        'clothing': 'fashion',
        'luxury': 'luxury watches',
        'beer': 'beer',
        'drink': 'soft drinks',
        'beverage': 'soft drinks'
    }
    
    for keyword, category in keywords_mapping.items():
        if keyword in industry_lower:
            return INDUSTRY_BRANDS.get(category, [])
    
    return []

def generate_questions(industry, num_questions):
    """Generate varied questions for the industry"""
    questions = []
    for i in range(num_questions):
        template = QUESTION_TEMPLATES[i % len(QUESTION_TEMPLATES)]
        question = template.format(industry=industry)
        questions.append(question)
    return questions

def analyze_brand_mentions(text, brands):
    """Analyze text for brand mentions and calculate probabilities with influencing factors"""
    brand_mentions = {}
    brand_factors = {}
    text_lower = text.lower()
    total_words = len(text_lower.split())
    sentences = text.split('.')
    
    for brand in brands:
        brand_lower = brand.lower()
        mentions = text_lower.count(brand_lower)
        
        # Analyze factors influencing appearance
        factors = {
            'mentioned': mentions > 0,
            'mention_count': mentions,
            'position': None,
            'context': [],
            'sentiment_indicators': [],
            'comparison_context': False,
            'recommendation_context': False,
            'question_context': False,
            'attributes_mentioned': []
        }
        
        if mentions > 0:
            # Calculate probability based on frequency and prominence
            probability = min(1.0, (mentions / max(total_words, 1)) * 100 + 0.3)
            
            # Find position in text (early mentions have more weight)
            first_occurrence = text_lower.find(brand_lower)
            position_percentage = (first_occurrence / len(text_lower)) * 100
            factors['position'] = f"First mention at {position_percentage:.1f}% of response"
            
            # Extract context around brand mentions
            context_words = []
            words = text_lower.split()
            for i, word in enumerate(words):
                if brand_lower in word:
                    start_idx = max(0, i - 5)
                    end_idx = min(len(words), i + 6)
                    context = ' '.join(words[start_idx:end_idx])
                    context_words.append(context)
            
            factors['context'] = context_words[:3]  # Keep first 3 contexts
            
            # Detect sentiment and recommendation indicators
            positive_words = ['best', 'excellent', 'top', 'leading', 'recommend', 'great', 'superior', 'outstanding', 'quality', 'reliable', 'popular', 'innovative']
            negative_words = ['worst', 'poor', 'avoid', 'disappointing', 'inferior', 'unreliable', 'expensive', 'overpriced']
            comparison_words = ['versus', 'vs', 'compared to', 'better than', 'worse than', 'alternative to']
            recommendation_words = ['recommend', 'suggest', 'consider', 'choose', 'pick', 'go with', 'opt for']
            question_words = ['should', 'which', 'what', 'how', 'can', 'would']
            
            # Product attributes that influence mentions
            attribute_keywords = {
                'innovation': ['innovative', 'innovation', 'cutting-edge', 'advanced', 'new technology'],
                'quality': ['quality', 'reliable', 'durable', 'well-made', 'premium'],
                'price': ['affordable', 'cheap', 'expensive', 'value', 'price', 'cost'],
                'performance': ['fast', 'powerful', 'efficient', 'performance', 'speed'],
                'design': ['design', 'beautiful', 'sleek', 'aesthetic', 'style'],
                'customer_service': ['support', 'service', 'warranty', 'customer care'],
                'reputation': ['trusted', 'reputable', 'well-known', 'established', 'brand name'],
                'features': ['features', 'functionality', 'capabilities', 'options']
            }
            
            text_around_brand = ' '.join(context_words)
            
            for word in positive_words:
                if word in text_around_brand:
                    factors['sentiment_indicators'].append(f'Positive: "{word}"')
            
            for word in negative_words:
                if word in text_around_brand:
                    factors['sentiment_indicators'].append(f'Negative: "{word}"')
            
            for word in comparison_words:
                if word in text_around_brand:
                    factors['comparison_context'] = True
            
            for word in recommendation_words:
                if word in text_around_brand:
                    factors['recommendation_context'] = True
            
            for word in question_words:
                if word in text_around_brand:
                    factors['question_context'] = True
            
            # Detect which attributes are mentioned
            for attribute, keywords in attribute_keywords.items():
                for keyword in keywords:
                    if keyword in text_around_brand:
                        factors['attributes_mentioned'].append(attribute)
                        break
            
        else:
            probability = 0.0
            # Analyze why brand was NOT mentioned
            factors['context'] = ['Brand not mentioned in response']
            
            # Check if other brands in the list were mentioned (competitive exclusion)
            other_brands_mentioned = []
            for other_brand in brands:
                if other_brand != brand and other_brand.lower() in text_lower:
                    other_brands_mentioned.append(other_brand)
            
            if other_brands_mentioned:
                factors['sentiment_indicators'].append(f'Competitors mentioned: {", ".join(other_brands_mentioned)}')
            else:
                factors['sentiment_indicators'].append('No brands from tracking list mentioned')
        
        brand_mentions[brand] = probability
        brand_factors[brand] = factors
    
    return brand_mentions, any(m > 0 for m in brand_mentions.values()), brand_factors

def query_chatgpt(question):
    """Query ChatGPT API"""
    try:
        response = openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": question}],
            temperature=0.7,
            max_tokens=500
        )
        return response.choices[0].message.content
    except Exception as e:
        st.error(f"ChatGPT API Error: {str(e)}")
        return None

def query_perplexity(question):
    """Query Perplexity API"""
    try:
        response = perplexity_client.chat.completions.create(
            model="sonar",
            messages=[{"role": "user", "content": question}],
            temperature=0.7,
            max_tokens=500
        )
        return response.choices[0].message.content
    except Exception as e:
        st.error(f"Perplexity API Error: {str(e)}")
        return None

def run_simulation(industry, brands, num_questions, platforms, progress_container):
    """Run automated simulation with multiple questions"""
    questions = generate_questions(industry, num_questions)
    results = []
    
    progress_bar = progress_container.progress(0)
    status_text = progress_container.empty()
    
    total_iterations = num_questions * len(platforms)
    current_iteration = 0
    
    for idx, question in enumerate(questions):
        for platform in platforms:
            status_text.text(f"Question {idx + 1}/{num_questions} on {platform}: {question}")
            
            response_text = None
            
            if platform == 'ChatGPT' and openai_client:
                response_text = query_chatgpt(question)
            elif platform == 'Perplexity' and perplexity_client:
                response_text = query_perplexity(question)
            
            if response_text:
                brand_mentions, has_mention, brand_factors = analyze_brand_mentions(response_text, brands)
                
                results.append({
                    'question_num': idx + 1,
                    'industry': industry,
                    'question': question,
                    'platform': platform,
                    'response': response_text,
                    'timestamp': datetime.now().isoformat(),
                    'brand_mentions': brand_mentions,
                    'has_brand_mention': has_mention,
                    'brand_factors': brand_factors
                })
            
            current_iteration += 1
            progress_bar.progress(current_iteration / total_iterations)
            time.sleep(0.5)
    
    progress_bar.empty()
    status_text.empty()
    
    return results

# Header
st.title("📊 AI Brand Mention Probability Tracker")
st.markdown("**Automated simulation: Ask multiple questions and analyze brand appearance probability**")

# API Status
st.subheader("🔌 API Connection Status")
col1, col2, col3 = st.columns([2, 2, 1])

with col1:
    if openai_client:
        st.success("✅ ChatGPT API Connected")
    else:
        st.error("❌ ChatGPT API Not Connected")

with col2:
    if perplexity_client:
        st.success("✅ Perplexity API Connected")
    else:
        st.error("❌ Perplexity API Not Connected")

with col3:
    if st.button("🔄 Reload"):
        st.cache_resource.clear()
        st.rerun()

# Platform Selection
available_platforms = []
if openai_client:
    available_platforms.append('ChatGPT')
if perplexity_client:
    available_platforms.append('Perplexity')

if available_platforms:
    st.info(f"💡 **Available platforms:** {', '.join(available_platforms)}")
    selected_platforms = st.multiselect(
        "Select platforms to query:",
        options=available_platforms,
        default=available_platforms,
        help="Choose which AI platforms to include in the simulation"
    )
    st.session_state.selected_platforms = selected_platforms
else:
    st.warning("⚠️ No API keys configured. Please check your .env file.")
    st.code("""# Add to your .env file:
OPENAI_API_KEY=sk-your-openai-key-here
PERPLEXITY_API_KEY=pplx-your-perplexity-key-here""")
    st.session_state.selected_platforms = []

st.divider()

# Configuration Section
st.header("⚙️ Configuration")

col1, col2 = st.columns(2)

with col1:
    st.subheader("🏷️ Brands to Track")
    
    new_brand = st.text_input("Enter brand name", key="new_brand_input", placeholder="e.g., Apple, Samsung, Tesla...")
    
    col_a, col_b = st.columns([1, 1])
    with col_a:
        if st.button("➕ Add Brand", use_container_width=True):
            if new_brand.strip() and new_brand not in st.session_state.brands:
                st.session_state.brands.append(new_brand.strip())
                st.success(f"Added {new_brand}!")
                st.rerun()
            elif new_brand in st.session_state.brands:
                st.warning("Brand already exists!")
    
    with col_b:
        if st.button("🗑️ Clear All Brands", use_container_width=True):
            st.session_state.brands = []
            st.rerun()
    
    # Suggest brands based on industry
    if st.session_state.industry:
        suggested = get_suggested_brands(st.session_state.industry)
        if suggested:
            st.info(f"💡 **Suggested brands for {st.session_state.industry}:**")
            
            # Show suggested brands in a grid with add buttons
            suggestions_to_show = [b for b in suggested if b not in st.session_state.brands][:12]
            
            if suggestions_to_show:
                # Display in rows of 3
                for i in range(0, len(suggestions_to_show), 3):
                    cols = st.columns(3)
                    for j, col in enumerate(cols):
                        if i + j < len(suggestions_to_show):
                            brand_name = suggestions_to_show[i + j]
                            with col:
                                if st.button(f"➕ {brand_name}", key=f"suggest_{brand_name}", use_container_width=True):
                                    st.session_state.brands.append(brand_name)
                                    st.rerun()
            else:
                st.success("✅ All suggested brands already added!")
    
    if st.session_state.brands:
        st.write("**Current brands:**")
        for idx, brand in enumerate(st.session_state.brands):
            col_x, col_y = st.columns([4, 1])
            with col_x:
                st.write(f"{idx + 1}. {brand}")
            with col_y:
                if st.button("❌", key=f"del_{brand}"):
                    st.session_state.brands.remove(brand)
                    st.rerun()
    else:
        st.info("No brands added yet")

with col2:
    st.subheader("🎯 Simulation Settings")
    
    industry_input = st.text_input(
        "Industry/Category", 
        value=st.session_state.industry,
        placeholder="e.g., smartphones, electric vehicles, coffee shops..."
    )
    st.session_state.industry = industry_input
    
    num_questions_input = st.slider(
        "Number of questions to simulate",
        min_value=5,
        max_value=50,
        value=st.session_state.num_questions,
        step=5
    )
    st.session_state.num_questions = num_questions_input
    
    if st.session_state.selected_platforms:
        st.info(f"Will test {num_questions_input} questions across {len(st.session_state.selected_platforms)} platform(s): {', '.join(st.session_state.selected_platforms)}")
    else:
        st.warning("No platforms selected")

st.divider()

# Run Simulation Button
can_run = (openai_client or perplexity_client) and st.session_state.brands and st.session_state.industry and st.session_state.selected_platforms

if st.button("🚀 Run Simulation", type="primary", disabled=not can_run):
    if not st.session_state.selected_platforms:
        st.error("Please select at least one platform!")
    elif not st.session_state.brands:
        st.error("Please add at least one brand!")
    elif not st.session_state.industry:
        st.error("Please enter an industry!")
    else:
        progress_container = st.container()
        
        with st.spinner("Running simulation..."):
            new_results = run_simulation(
                st.session_state.industry,
                st.session_state.brands,
                st.session_state.num_questions,
                st.session_state.selected_platforms,
                progress_container
            )
            st.session_state.results = new_results
            st.success(f"✅ Simulation complete! Analyzed {len(new_results)} responses.")
            st.rerun()

# Results Section
if st.session_state.results:
    st.divider()
    st.header("📊 Results")
    
    # Calculate statistics
    total_questions = len(st.session_state.results)
    platforms_used = list(set([r['platform'] for r in st.session_state.results]))
    
    # Overall brand appearance probability
    brand_appearance_count = {brand: 0 for brand in st.session_state.brands}
    brand_total_probability = {brand: 0.0 for brand in st.session_state.brands}
    brand_platform_stats = {brand: {platform: {'count': 0, 'total_prob': 0.0} for platform in platforms_used} for brand in st.session_state.brands}
    
    for result in st.session_state.results:
        for brand, probability in result['brand_mentions'].items():
            if probability > 0:
                brand_appearance_count[brand] += 1
                brand_platform_stats[brand][result['platform']]['count'] += 1
            brand_total_probability[brand] += probability
            brand_platform_stats[brand][result['platform']]['total_prob'] += probability
    
    # Calculate appearance probability
    brand_stats = []
    for brand in st.session_state.brands:
        appearance_probability = (brand_appearance_count[brand] / total_questions) * 100
        avg_mention_strength = (brand_total_probability[brand] / total_questions) * 100
        
        brand_stats.append({
            'Brand': brand,
            'Appearance Probability (%)': round(appearance_probability, 2),
            'Times Mentioned': brand_appearance_count[brand],
            'Avg Mention Strength (%)': round(avg_mention_strength, 2)
        })
    
    stats_df = pd.DataFrame(brand_stats)
    
    # Metrics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Responses", total_questions)
    with col2:
        st.metric("Platforms Used", len(platforms_used))
    with col3:
        questions_with_mentions = sum(1 for r in st.session_state.results if r['has_brand_mention'])
        st.metric("Responses with Brands", questions_with_mentions)
    with col4:
        mention_rate = (questions_with_mentions / total_questions) * 100
        st.metric("Overall Mention Rate", f"{mention_rate:.1f}%")
    
    st.divider()
    
    # Visualizations
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["📈 Probability Analysis", "🔄 Platform Comparison", "🎯 Influencing Factors", "💡 Recommendations", "📋 Detailed Stats", "📝 Question Log"])
    
    with tab1:
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Brand Appearance Probability")
            fig1 = px.bar(
                stats_df.sort_values('Appearance Probability (%)', ascending=False),
                x='Brand',
                y='Appearance Probability (%)',
                title='Probability of Brand Appearing in Responses',
                color='Appearance Probability (%)',
                color_continuous_scale='Viridis',
                text='Appearance Probability (%)'
            )
            fig1.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
            st.plotly_chart(fig1, use_container_width=True)
        
        with col2:
            st.subheader("Brand Mention Distribution")
            fig2 = px.pie(
                stats_df,
                values='Times Mentioned',
                names='Brand',
                title='Total Mentions Across All Questions',
                hole=0.4
            )
            st.plotly_chart(fig2, use_container_width=True)
        
        # Mention strength comparison
        st.subheader("Average Mention Strength")
        fig3 = px.bar(
            stats_df.sort_values('Avg Mention Strength (%)', ascending=False),
            x='Brand',
            y='Avg Mention Strength (%)',
            title='Average Strength of Brand Mentions',
            color='Avg Mention Strength (%)',
            color_continuous_scale='Blues'
        )
        st.plotly_chart(fig3, use_container_width=True)
    
    with tab2:
        st.subheader("Platform Comparison")
        
        if len(platforms_used) > 1:
            # Create comparison data
            comparison_data = []
            for brand in st.session_state.brands:
                for platform in platforms_used:
                    platform_results = [r for r in st.session_state.results if r['platform'] == platform]
                    if platform_results:
                        appearances = brand_platform_stats[brand][platform]['count']
                        appearance_prob = (appearances / len(platform_results)) * 100
                        
                        comparison_data.append({
                            'Brand': brand,
                            'Platform': platform,
                            'Appearance Probability (%)': round(appearance_prob, 2),
                            'Total Mentions': appearances
                        })
            
            comparison_df = pd.DataFrame(comparison_data)
            
            # Grouped bar chart
            fig4 = px.bar(
                comparison_df,
                x='Brand',
                y='Appearance Probability (%)',
                color='Platform',
                barmode='group',
                title='Brand Appearance Probability by Platform',
                text='Appearance Probability (%)'
            )
            fig4.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
            st.plotly_chart(fig4, use_container_width=True)
            
            # Heatmap
            pivot_data = comparison_df.pivot(index='Brand', columns='Platform', values='Appearance Probability (%)')
            fig5 = px.imshow(
                pivot_data,
                title='Brand Mention Heatmap Across Platforms',
                labels=dict(x="Platform", y="Brand", color="Probability (%)"),
                color_continuous_scale='RdYlGn',
                aspect='auto'
            )
            st.plotly_chart(fig5, use_container_width=True)
        else:
            st.info("Run simulation with multiple platforms to see comparison")
    
    with tab3:
        st.subheader("🎯 Factors Influencing Brand Appearance")
        
        # Overall factor analysis
        st.markdown("### Key Insights")
        
        # Analyze factors across all results
        total_positive_sentiment = {brand: 0 for brand in st.session_state.brands}
        total_negative_sentiment = {brand: 0 for brand in st.session_state.brands}
        total_comparisons = {brand: 0 for brand in st.session_state.brands}
        total_recommendations = {brand: 0 for brand in st.session_state.brands}
        early_mentions = {brand: 0 for brand in st.session_state.brands}
        
        for result in st.session_state.results:
            for brand in st.session_state.brands:
                factors = result['brand_factors'][brand]
                
                if factors['mentioned']:
                    # Count sentiment indicators
                    for indicator in factors['sentiment_indicators']:
                        if 'Positive:' in indicator:
                            total_positive_sentiment[brand] += 1
                        elif 'Negative:' in indicator:
                            total_negative_sentiment[brand] += 1
                    
                    # Count contexts
                    if factors['comparison_context']:
                        total_comparisons[brand] += 1
                    if factors['recommendation_context']:
                        total_recommendations[brand] += 1
                    
                    # Check if mentioned early (first 30% of response)
                    if factors['position'] and 'at' in factors['position']:
                        position_val = float(factors['position'].split('at ')[1].split('%')[0])
                        if position_val < 30:
                            early_mentions[brand] += 1
        
        # Create factor comparison chart
        factor_data = []
        for brand in st.session_state.brands:
            mentions = brand_appearance_count[brand]
            if mentions > 0:
                factor_data.append({
                    'Brand': brand,
                    'Positive Sentiment %': (total_positive_sentiment[brand] / mentions) * 100,
                    'Negative Sentiment %': (total_negative_sentiment[brand] / mentions) * 100,
                    'In Comparisons %': (total_comparisons[brand] / mentions) * 100,
                    'In Recommendations %': (total_recommendations[brand] / mentions) * 100,
                    'Early Mentions %': (early_mentions[brand] / mentions) * 100
                })
        
        if factor_data:
            factor_df = pd.DataFrame(factor_data)
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("Sentiment Analysis")
                fig_sentiment = px.bar(
                    factor_df,
                    x='Brand',
                    y=['Positive Sentiment %', 'Negative Sentiment %'],
                    title='Sentiment When Brand is Mentioned',
                    barmode='group',
                    color_discrete_map={'Positive Sentiment %': 'green', 'Negative Sentiment %': 'red'}
                )
                st.plotly_chart(fig_sentiment, use_container_width=True)
            
            with col2:
                st.subheader("Context Analysis")
                fig_context = px.bar(
                    factor_df,
                    x='Brand',
                    y=['In Comparisons %', 'In Recommendations %', 'Early Mentions %'],
                    title='Context Factors When Brand Appears',
                    barmode='group'
                )
                st.plotly_chart(fig_context, use_container_width=True)
            
            # Detailed factor table
            st.subheader("Detailed Factor Analysis")
            st.dataframe(factor_df, use_container_width=True, hide_index=True)
            
            # Key insights
            st.markdown("### 📊 Key Findings")
            
            # Find brand with most positive sentiment
            if not factor_df.empty:
                most_positive = factor_df.loc[factor_df['Positive Sentiment %'].idxmax()]
                most_recommended = factor_df.loc[factor_df['In Recommendations %'].idxmax()]
                most_compared = factor_df.loc[factor_df['In Comparisons %'].idxmax()]
                most_early = factor_df.loc[factor_df['Early Mentions %'].idxmax()]
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.success(f"**Most Positive Sentiment:** {most_positive['Brand']} ({most_positive['Positive Sentiment %']:.1f}%)")
                    st.info(f"**Most Recommended:** {most_recommended['Brand']} ({most_recommended['In Recommendations %']:.1f}%)")
                
                with col2:
                    st.warning(f"**Most Compared:** {most_compared['Brand']} ({most_compared['In Comparisons %']:.1f}%)")
                    st.success(f"**Most Early Mentions:** {most_early['Brand']} ({most_early['Early Mentions %']:.1f}%)")
        else:
            st.info("No mention data available for factor analysis")
        
        # Why brands DON'T appear analysis
        st.markdown("---")
        st.subheader("🚫 Why Brands Don't Appear")
        
        non_mention_reasons = {brand: {'competitor_present': 0, 'no_brands': 0, 'total_absent': 0} for brand in st.session_state.brands}
        
        for result in st.session_state.results:
            for brand in st.session_state.brands:
                factors = result['brand_factors'][brand]
                if not factors['mentioned']:
                    non_mention_reasons[brand]['total_absent'] += 1
                    
                    for indicator in factors['sentiment_indicators']:
                        if 'Competitors mentioned:' in indicator:
                            non_mention_reasons[brand]['competitor_present'] += 1
                        elif 'No brands from tracking list mentioned' in indicator:
                            non_mention_reasons[brand]['no_brands'] += 1
        
        absence_data = []
        for brand, reasons in non_mention_reasons.items():
            if reasons['total_absent'] > 0:
                absence_data.append({
                    'Brand': brand,
                    'Total Times Absent': reasons['total_absent'],
                    'Competitors Present (%)': (reasons['competitor_present'] / reasons['total_absent']) * 100,
                    'No Brands Mentioned (%)': (reasons['no_brands'] / reasons['total_absent']) * 100
                })
        
        if absence_data:
            absence_df = pd.DataFrame(absence_data)
            
            fig_absence = px.bar(
                absence_df,
                x='Brand',
                y=['Competitors Present (%)', 'No Brands Mentioned (%)'],
                title='Reasons for Brand Absence',
                barmode='stack',
                color_discrete_map={'Competitors Present (%)': '#ff7f0e', 'No Brands Mentioned (%)': '#d62728'}
            )
            st.plotly_chart(fig_absence, use_container_width=True)
            
            st.dataframe(absence_df, use_container_width=True, hide_index=True)
    
    with tab4:
        st.subheader("💡 Strategic Recommendations for Brands")
        st.markdown("### How to Increase Brand Visibility in AI Responses")
        
        # Analyze what makes successful brands successful
        st.markdown("---")
        
        # Calculate comprehensive brand performance metrics
        brand_performance = []
        brand_attributes_analysis = {brand: {} for brand in st.session_state.brands}
        
        for brand in st.session_state.brands:
            mentions = brand_appearance_count[brand]
            total_responses = len(st.session_state.results)
            appearance_rate = (mentions / total_responses) * 100 if total_responses > 0 else 0
            
            # Aggregate attributes mentioned for this brand
            attributes_count = {}
            positive_count = 0
            negative_count = 0
            early_mention_count = 0
            recommendation_count = 0
            
            for result in st.session_state.results:
                factors = result['brand_factors'][brand]
                
                if factors['mentioned']:
                    # Count attributes
                    for attr in factors['attributes_mentioned']:
                        attributes_count[attr] = attributes_count.get(attr, 0) + 1
                    
                    # Count sentiment
                    for indicator in factors['sentiment_indicators']:
                        if 'Positive:' in indicator:
                            positive_count += 1
                        elif 'Negative:' in indicator:
                            negative_count += 1
                    
                    # Early mentions
                    if factors['position'] and 'at' in factors['position']:
                        position_val = float(factors['position'].split('at ')[1].split('%')[0])
                        if position_val < 30:
                            early_mention_count += 1
                    
                    # Recommendations
                    if factors['recommendation_context']:
                        recommendation_count += 1
            
            brand_attributes_analysis[brand] = attributes_count
            
            brand_performance.append({
                'brand': brand,
                'appearance_rate': appearance_rate,
                'mentions': mentions,
                'positive_sentiment': positive_count,
                'negative_sentiment': negative_count,
                'early_mentions': early_mention_count,
                'recommendations': recommendation_count,
                'top_attributes': sorted(attributes_count.items(), key=lambda x: x[1], reverse=True)[:3]
            })
        
        # Sort by appearance rate
        brand_performance.sort(key=lambda x: x['appearance_rate'], reverse=True)
        
        # Generate recommendations for each brand
        for perf in brand_performance:
            brand = perf['brand']
            appearance_rate = perf['appearance_rate']
            
            with st.expander(f"📊 Recommendations for **{brand}** (Appearance Rate: {appearance_rate:.1f}%)", expanded=True):
                
                col1, col2 = st.columns([1, 1])
                
                with col1:
                    st.markdown("#### 📈 Current Performance")
                    st.metric("Appearance Rate", f"{appearance_rate:.1f}%")
                    st.metric("Total Mentions", perf['mentions'])
                    st.metric("Recommendation Context", f"{perf['recommendations']} times")
                    
                    if perf['top_attributes']:
                        st.markdown("**Associated Attributes:**")
                        for attr, count in perf['top_attributes']:
                            st.write(f"• {attr.replace('_', ' ').title()}: {count} times")
                
                with col2:
                    st.markdown("#### 🎯 Key Recommendations")
                    
                    recommendations = []
                    
                    # Low appearance rate recommendations
                    if appearance_rate < 30:
                        recommendations.append("🔴 **Critical:** Very low visibility. Immediate action needed.")
                        recommendations.append("• **Increase online presence:** Publish more high-quality content on authoritative websites")
                        recommendations.append("• **SEO optimization:** Ensure brand appears in top search results for industry keywords")
                        recommendations.append("• **Press releases:** Issue newsworthy announcements on major news platforms")
                    elif appearance_rate < 50:
                        recommendations.append("🟡 **Moderate:** Good presence but room for improvement")
                        recommendations.append("• **Content marketing:** Create thought leadership articles and case studies")
                        recommendations.append("• **Industry partnerships:** Collaborate with well-known entities for co-branding")
                    else:
                        recommendations.append("🟢 **Strong:** Excellent visibility")
                        recommendations.append("• **Maintain momentum:** Continue current strategies")
                        recommendations.append("• **Brand protection:** Monitor and respond to competitor comparisons")
                    
                    # Sentiment-based recommendations
                    if perf['negative_sentiment'] > perf['positive_sentiment']:
                        recommendations.append("⚠️ **Negative sentiment detected:**")
                        recommendations.append("• **Reputation management:** Address customer concerns publicly")
                        recommendations.append("• **Review generation:** Encourage satisfied customers to share experiences")
                    elif perf['positive_sentiment'] > 0:
                        recommendations.append("✅ **Positive sentiment present:**")
                        recommendations.append("• **Amplify success stories:** Showcase customer testimonials prominently")
                    
                    # Attribute-based recommendations
                    all_attributes = {'innovation', 'quality', 'price', 'performance', 'design', 
                                    'customer_service', 'reputation', 'features'}
                    mentioned_attrs = set(attr for attr, _ in perf['top_attributes'])
                    missing_attrs = all_attributes - mentioned_attrs
                    
                    if missing_attrs:
                        recommendations.append("📢 **Underrepresented attributes:**")
                        for attr in list(missing_attrs)[:3]:
                            attr_name = attr.replace('_', ' ').title()
                            recommendations.append(f"• **{attr_name}:** Create content highlighting this aspect")
                    
                    # Early mention recommendations
                    if perf['early_mentions'] < perf['mentions'] * 0.3:
                        recommendations.append("⏫ **Low prominence:**")
                        recommendations.append("• **Featured content:** Get brand featured in introductory sections of articles")
                        recommendations.append("• **Award nominations:** Apply for industry awards to increase top-of-mind awareness")
                    
                    for rec in recommendations:
                        st.markdown(rec)
                
                st.markdown("---")
                st.markdown("#### 🔍 Competitive Analysis")
                
                # Find competitors (other brands with similar or better performance)
                competitors = [p for p in brand_performance if p['brand'] != brand and abs(p['appearance_rate'] - appearance_rate) < 20]
                
                if competitors:
                    st.write(f"**Brands in similar range ({appearance_rate-10:.0f}%-{appearance_rate+10:.0f}%):**")
                    for comp in competitors[:3]:
                        comp_attrs = [attr for attr, _ in comp['top_attributes']]
                        st.write(f"• **{comp['brand']}** ({comp['appearance_rate']:.1f}%) - Strong in: {', '.join([a.replace('_', ' ') for a in comp_attrs[:2]])}")
                
                # Find what top performers do differently
                if appearance_rate < 60 and brand_performance[0]['appearance_rate'] > appearance_rate:
                    top_brand = brand_performance[0]
                    st.markdown("#### 🏆 Learn from Top Performer")
                    st.write(f"**{top_brand['brand']}** ({top_brand['appearance_rate']:.1f}%) succeeds by:")
                    
                    top_attrs = [attr for attr, _ in top_brand['top_attributes']]
                    current_attrs = [attr for attr, _ in perf['top_attributes']]
                    
                    differential_attrs = set(top_attrs) - set(current_attrs)
                    if differential_attrs:
                        st.write("• Strong association with: " + ", ".join([a.replace('_', ' ').title() for a in differential_attrs]))
                    
                    if top_brand['positive_sentiment'] > perf['positive_sentiment']:
                        st.write(f"• Higher positive sentiment ({top_brand['positive_sentiment']} vs {perf['positive_sentiment']} instances)")
                    
                    if top_brand['recommendations'] > perf['recommendations']:
                        st.write(f"• More frequently recommended ({top_brand['recommendations']} vs {perf['recommendations']} times)")
        
        # General strategic recommendations
        st.markdown("---")
        st.markdown("### 🌐 Universal Strategies to Improve AI Visibility")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("""
            #### Content Strategy
            1. **Wikipedia presence:** Ensure accurate, comprehensive Wikipedia page
            2. **News coverage:** Get featured in major news outlets (Reuters, Bloomberg, TechCrunch)
            3. **Industry reports:** Be included in Gartner, Forrester, IDC reports
            4. **Academic citations:** Support research that references your brand
            5. **Expert reviews:** Secure reviews from respected industry experts
            
            #### SEO & Digital Footprint
            1. **Structured data:** Implement schema.org markup on your website
            2. **Authority backlinks:** Get links from .edu, .gov, major publications
            3. **Consistent NAP:** Ensure Name, Address, Phone consistent everywhere
            4. **Rich snippets:** Optimize for featured snippets in search results
            """)
        
        with col2:
            st.markdown("""
            #### Reputation Management
            1. **Review platforms:** Maintain 4+ star ratings on major platforms
            2. **Social proof:** Showcase customer count, awards, certifications
            3. **Thought leadership:** C-level executives publish on LinkedIn, Forbes
            4. **Crisis response:** Quickly address negative press or incidents
            
            #### Data Sources AI Models Use
            1. **Common Crawl:** Ensure your site is crawlable and indexed
            2. **Reddit/Forums:** Participate authentically in community discussions
            3. **GitHub:** Open source tools or contributions (for tech brands)
            4. **Industry databases:** Get listed in relevant trade association databases
            5. **Press release wires:** Use AP, Business Wire for announcements
            """)
        
        st.markdown("---")
        st.info("💡 **Pro Tip:** AI models prioritize authoritative, frequently-cited sources. Focus on getting mentioned in high-authority publications and websites that are commonly referenced across the web.")
    
    with tab6:
        st.subheader("Comprehensive Brand Statistics")
        st.dataframe(
            stats_df.sort_values('Appearance Probability (%)', ascending=False),
            use_container_width=True,
            hide_index=True
        )
        
        # Export functionality
        if st.button("📥 Export Results to CSV"):
            export_data = []
            for result in st.session_state.results:
                for brand, probability in result['brand_mentions'].items():
                    export_data.append({
                        'Question Number': result['question_num'],
                        'Timestamp': result['timestamp'],
                        'Industry': result['industry'],
                        'Platform': result['platform'],
                        'Question': result['question'],
                        'Brand': brand,
                        'Mentioned': 'Yes' if probability > 0 else 'No',
                        'Mention Probability (%)': round(probability * 100, 2),
                        'Context': ', '.join(result['brand_factors'][brand].get('context', []))[:100],
                        'Attributes': ', '.join(result['brand_factors'][brand].get('attributes_mentioned', []))
                    })
            
            export_df = pd.DataFrame(export_data)
            csv = export_df.to_csv(index=False)
            st.download_button(
                label="Download Full Results CSV",
                data=csv,
                file_name=f"brand_probability_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )
    
    with tab5:
        st.subheader("Question-by-Question Analysis")
        
        for result in st.session_state.results:
            with st.expander(f"Q{result['question_num']} ({result['platform']}): {result['question']}", expanded=False):
                st.write(f"**Platform:** {result['platform']}")
                st.write(f"**Response Preview:** {result['response'][:200]}...")
                
                st.markdown("---")
                st.write("**Brand Analysis:**")
                
                for brand in st.session_state.brands:
                    probability = result['brand_mentions'][brand]
                    factors = result['brand_factors'][brand]
                    
                    if probability > 0:
                        st.markdown(f"### ✅ {brand} - Mentioned ({probability * 100:.2f}%)")
                        
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.markdown("**Influencing Factors:**")
                            st.write(f"• Mentions: {factors['mention_count']}")
                            if factors['position']:
                                st.write(f"• Position: {factors['position']}")
                            if factors['comparison_context']:
                                st.write("• ⚖️ Mentioned in comparison")
                            if factors['recommendation_context']:
                                st.write("• 👍 Mentioned in recommendation")
                            if factors['question_context']:
                                st.write("• ❓ Mentioned in question/query context")
                            
                            # Show attributes
                            if factors['attributes_mentioned']:
                                st.write("**Attributes Associated:**")
                                for attr in factors['attributes_mentioned']:
                                    st.write(f"  • {attr.replace('_', ' ').title()}")
                        
                        with col2:
                            st.markdown("**Sentiment Indicators:**")
                            if factors['sentiment_indicators']:
                                for indicator in factors['sentiment_indicators']:
                                    if 'Positive:' in indicator:
                                        st.write(f"🟢 {indicator}")
                                    elif 'Negative:' in indicator:
                                        st.write(f"🔴 {indicator}")
                                    else:
                                        st.write(f"• {indicator}")
                            else:
                                st.write("• Neutral mention")
                        
                        if factors['context']:
                            st.markdown("**Context Snippets:**")
                            for i, context in enumerate(factors['context'][:2], 1):
                                st.text(f"{i}. ...{context}...")
                    
                    else:
                        with st.container():
                            st.markdown(f"### ❌ {brand} - Not Mentioned")
                            st.markdown("**Reasons:**")
                            
                            if factors['sentiment_indicators']:
                                for indicator in factors['sentiment_indicators']:
                                    st.write(f"• {indicator}")
                            else:
                                st.write("• Brand not relevant to this query response")
                
                st.markdown("---")
    
    # Clear results
    if st.button("🗑️ Clear All Results"):
        st.session_state.results = []
        st.rerun()

# Footer
st.divider()
st.markdown("""
<div style='text-align: center; color: gray; padding: 20px;'>
    <small>AI Brand Mention Probability Tracker | Automated Question Simulation | Powered by ChatGPT & Perplexity</small>
</div>
""", unsafe_allow_html=True)
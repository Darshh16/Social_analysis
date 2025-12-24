import random
from datetime import datetime, timedelta
from django.utils import timezone
from django.db.models import Avg, Sum, Count
from .models import *
import re

def generate_sample_posts(account, count=30):
    post_types = ['reel', 'carousel', 'static', 'story', 'video']
    
    captions = [
        "Check out this amazing content! #viral #trending",
        "New day, new opportunities! 🚀 #motivation",
        "Behind the scenes of our latest project",
        "Throwback to better times 📸 #memories",
        "Product launch coming soon! Stay tuned",
        "Tips and tricks you need to know",
        "Collaborating with amazing people",
        "Sunday vibes ✨ #weekend",
        "The secret to success is... #business",
        "Transform your life in 30 days"
    ]
    
    for i in range(count):
        days_ago = random.randint(0, 90)
        posted_at = timezone.now() - timedelta(days=days_ago, hours=random.randint(0, 23))
        
        likes = random.randint(100, 10000)
        comments = random.randint(10, 500)
        shares = random.randint(5, 200)
        views = likes * random.randint(3, 10)
        reach = int(views * 0.8)
        
        post = Post.objects.create(
            account=account,
            post_id=f"{account.platform}_{account.username}_{i}_{int(time.time())}",
            post_type=random.choice(post_types),
            caption=random.choice(captions),
            url=f"https://{account.platform}.com/{account.username}/post/{i}",
            likes=likes,
            comments=comments,
            shares=shares,
            views=views,
            reach=reach,
            posted_at=posted_at
        )
        
        post.calculate_engagement_rate()
        post.save()
        
        hashtags = re.findall(r'#(\w+)', post.caption)
        for tag in hashtags:
            hashtag, created = Hashtag.objects.get_or_create(tag=tag)
            hashtag.total_uses += 1
            hashtag.save()
            PostHashtag.objects.get_or_create(post=post, hashtag=hashtag)
        
        PostAnalytics.objects.create(
            post=post,
            hour_0=int(likes * 0.1),
            hour_1=int(likes * 0.2),
            hour_3=int(likes * 0.4),
            hour_6=int(likes * 0.6),
            hour_12=int(likes * 0.8),
            hour_24=likes,
            hour_48=int(likes * 1.1),
            hour_72=int(likes * 1.15),
            sentiment_score=random.uniform(0.5, 1.0),
            viral_score=random.uniform(30, 95)
        )

import time

def process_natural_language_query(user, query):
    query_lower = query.lower()
    
    posts = Post.objects.filter(account__user=user)
    
    if 'best' in query_lower and 'post' in query_lower:
        top_post = posts.order_by('-engagement_rate').first()
        if top_post:
            return f"Your best performing post was on {top_post.account.platform} with {top_post.engagement_rate:.2f}% engagement rate. It received {top_post.likes} likes, {top_post.comments} comments, and {top_post.shares} shares. Posted on {top_post.posted_at.strftime('%B %d, %Y')}."
        return "No posts found."
    
    if 'worst' in query_lower and 'post' in query_lower:
        worst_post = posts.order_by('engagement_rate').first()
        if worst_post:
            return f"Your lowest performing post was on {worst_post.account.platform} with {worst_post.engagement_rate:.2f}% engagement rate. Consider analyzing what went wrong - was it the timing, content type, or hashtags?"
        return "No posts found."
    
    if 'engagement' in query_lower and 'rate' in query_lower:
        avg_engagement = posts.aggregate(avg=Avg('engagement_rate'))['avg']
        if avg_engagement:
            return f"Your average engagement rate across all posts is {avg_engagement:.2f}%. Industry average is typically 3-6%, so you're {'performing well!' if avg_engagement > 4 else 'below average. Consider improving your content strategy.'}"
        return "No engagement data available."
    
    if 'total' in query_lower and 'likes' in query_lower:
        total_likes = posts.aggregate(total=Sum('likes'))['total'] or 0
        return f"You have received a total of {total_likes:,} likes across all your posts! Keep up the great work."
    
    if 'last' in query_lower and ('month' in query_lower or 'week' in query_lower):
        if 'month' in query_lower:
            date_threshold = timezone.now() - timedelta(days=30)
            period = "last month"
        else:
            date_threshold = timezone.now() - timedelta(days=7)
            period = "last week"
        
        recent_posts = posts.filter(posted_at__gte=date_threshold)
        count = recent_posts.count()
        total_engagement = recent_posts.aggregate(
            likes=Sum('likes'),
            comments=Sum('comments'),
            shares=Sum('shares')
        )
        return f"In the {period}, you posted {count} times with {total_engagement['likes']} likes, {total_engagement['comments']} comments, and {total_engagement['shares']} shares."
    
    if 'reel' in query_lower or 'carousel' in query_lower or 'static' in query_lower:
        post_type = 'reel' if 'reel' in query_lower else 'carousel' if 'carousel' in query_lower else 'static'
        type_posts = posts.filter(post_type=post_type)
        avg_eng = type_posts.aggregate(avg=Avg('engagement_rate'))['avg']
        count = type_posts.count()
        if avg_eng:
            return f"Your {post_type} posts have an average engagement rate of {avg_eng:.2f}% across {count} posts. {'Reels' if post_type == 'reel' else 'Carousels' if post_type == 'carousel' else 'Static posts'} are {'performing excellently!' if avg_eng > 5 else 'performing average.'}"
        return f"No {post_type} posts found."
    
    if 'hashtag' in query_lower:
        top_hashtags = Hashtag.objects.filter(
            posthashtag__post__account__user=user
        ).annotate(
            uses=Count('posthashtag'),
            avg_eng=Avg('posthashtag__post__engagement_rate')
        ).order_by('-avg_eng')[:3]
        
        if top_hashtags:
            result = "Your top performing hashtags are: "
            for ht in top_hashtags:
                result += f"#{ht.tag} ({ht.avg_eng:.2f}% avg engagement), "
            return result[:-2]
        return "No hashtag data available."
    
    if 'when' in query_lower and 'post' in query_lower:
        hourly_performance = {}
        for post in posts:
            hour = post.posted_at.hour
            if hour not in hourly_performance:
                hourly_performance[hour] = []
            hourly_performance[hour].append(post.engagement_rate)
        
        best_hour = max(hourly_performance.items(), key=lambda x: sum(x[1])/len(x[1]))
        return f"Based on your historical data, the best time to post is around {best_hour[0]:02d}:00 hours with an average engagement rate of {sum(best_hour[1])/len(best_hour[1]):.2f}%."
    
    if 'instagram' in query_lower or 'twitter' in query_lower or 'facebook' in query_lower:
        platform = 'instagram' if 'instagram' in query_lower else 'twitter' if 'twitter' in query_lower else 'facebook'
        platform_posts = posts.filter(account__platform=platform)
        stats = platform_posts.aggregate(
            count=Count('id'),
            avg_eng=Avg('engagement_rate'),
            total_likes=Sum('likes')
        )
        if stats['count']:
            return f"On {platform.capitalize()}, you have {stats['count']} posts with an average engagement rate of {stats['avg_eng']:.2f}% and {stats['total_likes']:,} total likes."
        return f"No posts found on {platform.capitalize()}."
    
    return "I analyzed your query but need more specific information. Try asking about: 'best post', 'engagement rate', 'total likes', 'last week performance', 'reel vs carousel', 'best hashtags', or 'when to post'."

def generate_ai_insights(user):
    posts = Post.objects.filter(account__user=user)
    
    if not posts.exists():
        return
    
    AIInsight.objects.filter(user=user, is_read=False).delete()
    
    avg_engagement = posts.aggregate(avg=Avg('engagement_rate'))['avg']
    if avg_engagement and avg_engagement < 3:
        AIInsight.objects.create(
            user=user,
            insight_type='warning',
            title='Low Engagement Rate Detected',
            description=f'Your average engagement rate is {avg_engagement:.2f}%, which is below the industry standard of 3-6%. Consider experimenting with different content types, posting times, and hashtags.',
            priority=5
        )
    
    post_type_performance = posts.values('post_type').annotate(
        avg_eng=Avg('engagement_rate'),
        count=Count('id')
    ).order_by('-avg_eng')
    
    if len(post_type_performance) > 1:
        best_type = post_type_performance[0]
        AIInsight.objects.create(
            user=user,
            insight_type='recommendation',
            title=f'{best_type["post_type"].title()}s Are Your Best Performers',
            description=f'Your {best_type["post_type"]} posts have {best_type["avg_eng"]:.2f}% average engagement rate. Consider creating more {best_type["post_type"]} content to maximize reach.',
            priority=4
        )
    
    recent_posts = posts.filter(posted_at__gte=timezone.now() - timedelta(days=7))
    if recent_posts.count() < 3:
        AIInsight.objects.create(
            user=user,
            insight_type='opportunity',
            title='Posting Frequency Is Low',
            description='You have posted less than 3 times in the last week. Consistent posting (3-5 times per week) can significantly improve your reach and engagement.',
            priority=3
        )
    
    top_posts = posts.order_by('-engagement_rate')[:5]
    common_hashtags = {}
    for post in top_posts:
        tags = re.findall(r'#(\w+)', post.caption)
        for tag in tags:
            common_hashtags[tag] = common_hashtags.get(tag, 0) + 1
    
    if common_hashtags:
        top_tag = max(common_hashtags.items(), key=lambda x: x[1])
        AIInsight.objects.create(
            user=user,
            insight_type='trend',
            title=f'#{top_tag[0]} Is Your Top Hashtag',
            description=f'The hashtag #{top_tag[0]} appears in {top_tag[1]} of your top performing posts. Continue using this hashtag and explore related tags.',
            priority=2
        )

def calculate_best_posting_times(account):
    posts = Post.objects.filter(account=account)
    
    hourly_performance = {}
    for hour in range(24):
        hour_posts = posts.filter(posted_at__hour=hour)
        if hour_posts.exists():
            avg_eng = hour_posts.aggregate(avg=Avg('engagement_rate'))['avg']
            hourly_performance[hour] = avg_eng
    
    sorted_hours = sorted(hourly_performance.items(), key=lambda x: x[1], reverse=True)
    
    return sorted_hours[:5]

def generate_posting_heatmap(user):
    posts = Post.objects.filter(account__user=user)
    
    heatmap = []
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    
    for day_num in range(7):
        day_data = {'day': days[day_num], 'hours': []}
        for hour in range(24):
            hour_posts = posts.filter(
                posted_at__week_day=day_num+2 if day_num < 6 else 1,
                posted_at__hour=hour
            )
            avg_eng = hour_posts.aggregate(avg=Avg('engagement_rate'))['avg'] or 0
            day_data['hours'].append(round(avg_eng, 2))
        heatmap.append(day_data)
    
    return heatmap

def analyze_competitor(user, username, platform):
    """
    Analyze a competitor's Instagram profile using real data from Instaloader.
    Falls back to estimation if the profile is private or unavailable.
    """
    from instaloader import Instaloader, Profile
    from datetime import datetime, timedelta
    
    # Initialize variables for competitor data
    followers = 0
    avg_engagement_rate = 0.0
    posting_frequency = 0.0
    top_content_type = 'photo'
    is_real_data = False
    error_message = None
    
    # Only fetch real data for Instagram platform
    if platform == 'instagram':
        try:
            L = Instaloader()
            profile = Profile.from_username(L.context, username)
            
            # Check if profile is private
            if profile.is_private:
                error_message = f"@{username}'s profile is private. Using estimated data."
            else:
                is_real_data = True
                followers = profile.followers
                
                # Analyze recent posts (up to 12 posts for performance)
                posts_data = []
                content_type_counts = {'reel': 0, 'carousel': 0, 'photo': 0, 'video': 0}
                post_dates = []
                
                post_count = 0
                for post in profile.get_posts():
                    if post_count >= 12:
                        break
                    
                    # Calculate engagement for this post
                    likes = post.likes
                    comments = post.comments
                    engagement = ((likes + comments) / max(followers, 1)) * 100
                    posts_data.append(engagement)
                    post_dates.append(post.date_utc)
                    
                    # Determine content type
                    if post.is_video:
                        if hasattr(post, 'product_type') and post.product_type == 'clips':
                            content_type_counts['reel'] += 1
                        else:
                            content_type_counts['video'] += 1
                    elif hasattr(post, 'mediacount') and post.mediacount > 1:
                        content_type_counts['carousel'] += 1
                    else:
                        content_type_counts['photo'] += 1
                    
                    post_count += 1
                
                # Calculate average engagement rate
                if posts_data:
                    avg_engagement_rate = sum(posts_data) / len(posts_data)
                
                # Calculate posting frequency (posts per week)
                if len(post_dates) >= 2:
                    date_range = (max(post_dates) - min(post_dates)).days
                    if date_range > 0:
                        posting_frequency = (len(post_dates) / date_range) * 7
                    else:
                        posting_frequency = len(post_dates)
                elif len(post_dates) == 1:
                    posting_frequency = 1.0
                
                # Determine top content type
                if content_type_counts:
                    top_content_type = max(content_type_counts.items(), key=lambda x: x[1])[0]
                
        except Exception as e:
            error_message = f"Could not fetch @{username}: {str(e)}. Using estimated data."
            # Fall back to random data if scraping fails
            followers = random.randint(5000, 100000)
            avg_engagement_rate = random.uniform(2.5, 8.0)
            posting_frequency = random.uniform(3, 15)
            top_content_type = random.choice(['reel', 'carousel', 'photo'])
    else:
        # For non-Instagram platforms, use mock data (API integration needed)
        error_message = f"{platform.title()} analysis requires API integration. Using estimated data."
        followers = random.randint(5000, 100000)
        avg_engagement_rate = random.uniform(2.5, 8.0)
        posting_frequency = random.uniform(3, 15)
        top_content_type = random.choice(['reel', 'carousel', 'photo'])
    
    # Save or update competitor analysis in database
    analysis, created = CompetitorAnalysis.objects.update_or_create(
        user=user,
        competitor_username=username,
        platform=platform,
        defaults={
            'followers': followers,
            'avg_engagement_rate': round(avg_engagement_rate, 2),
            'posting_frequency': round(posting_frequency, 1),
            'top_content_type': top_content_type
        }
    )
    
    # Get user's own data for comparison
    user_posts = Post.objects.filter(account__user=user, account__platform=platform)
    user_avg_eng = user_posts.aggregate(avg=Avg('engagement_rate'))['avg'] or 0
    
    # Get user's follower count
    user_account = SocialAccount.objects.filter(user=user, platform=platform).first()
    user_followers = user_account.followers_count if user_account else 0
    
    # Calculate user's posting frequency
    user_post_dates = list(user_posts.values_list('posted_at', flat=True).order_by('-posted_at')[:12])
    user_posting_frequency = 0.0
    if len(user_post_dates) >= 2:
        date_range = (max(user_post_dates) - min(user_post_dates)).days
        if date_range > 0:
            user_posting_frequency = (len(user_post_dates) / date_range) * 7
    
    # Define engagement rate benchmarks by follower tier (Instagram industry standards)
    def get_benchmark_tier(follower_count):
        if follower_count < 1000:
            return {'name': 'Starter', 'avg_engagement': 8.0, 'good_engagement': 10.0}
        elif follower_count < 10000:
            return {'name': 'Nano', 'avg_engagement': 5.0, 'good_engagement': 7.0}
        elif follower_count < 50000:
            return {'name': 'Micro', 'avg_engagement': 3.5, 'good_engagement': 5.0}
        elif follower_count < 500000:
            return {'name': 'Mid-tier', 'avg_engagement': 2.0, 'good_engagement': 3.5}
        elif follower_count < 1000000:
            return {'name': 'Macro', 'avg_engagement': 1.5, 'good_engagement': 2.5}
        else:
            return {'name': 'Mega/Celebrity', 'avg_engagement': 0.5, 'good_engagement': 1.5}
    
    user_tier = get_benchmark_tier(user_followers)
    competitor_tier = get_benchmark_tier(followers)
    
    # Determine if accounts are in comparable tiers
    tier_names = ['Starter', 'Nano', 'Micro', 'Mid-tier', 'Macro', 'Mega/Celebrity']
    user_tier_idx = tier_names.index(user_tier['name'])
    competitor_tier_idx = tier_names.index(competitor_tier['name'])
    tier_difference = abs(user_tier_idx - competitor_tier_idx)
    
    # Calculate performance based on tier benchmarks
    user_vs_benchmark = user_avg_eng / user_tier['avg_engagement'] if user_tier['avg_engagement'] > 0 else 0
    competitor_vs_benchmark = avg_engagement_rate / competitor_tier['avg_engagement'] if competitor_tier['avg_engagement'] > 0 else 0
    
    # Fair performance comparison (normalized to tier benchmarks)
    if tier_difference >= 2:
        # Very different tier sizes - can't directly compare
        performance = 'Not Comparable'
        performance_note = f"⚠️ Different leagues: You're {user_tier['name']} ({user_followers:,} followers), they're {competitor_tier['name']} ({followers:,} followers)"
    else:
        # Compare how each performs relative to their tier benchmark
        if user_vs_benchmark > competitor_vs_benchmark:
            performance = 'Better (relative)'
            performance_note = f"You outperform your tier benchmark by {(user_vs_benchmark-1)*100:.0f}%"
        elif user_vs_benchmark < competitor_vs_benchmark:
            performance = 'Worse (relative)'
            performance_note = f"Competitor outperforms their tier benchmark better than you"
        else:
            performance = 'Similar'
            performance_note = "Both performing similarly relative to benchmarks"
    
    # Build comprehensive strategic tips
    strategic_tips = []
    
    # 1. Follower Tier Context (IMPORTANT - explains why raw comparison is misleading)
    if tier_difference >= 2:
        strategic_tips.append({
            'category': 'Context',
            'priority': 'high',
            'icon': '⚠️',
            'title': 'Different Follower Tiers - Direct Comparison Invalid',
            'description': f"You ({user_tier['name']}: {user_followers:,} followers) vs Competitor ({competitor_tier['name']}: {followers:,} followers). Raw engagement rates are NOT comparable across tiers.",
            'actions': [
                f"Your tier benchmark: {user_tier['avg_engagement']:.1f}% avg, {user_tier['good_engagement']:.1f}% is good",
                f"Their tier benchmark: {competitor_tier['avg_engagement']:.1f}% avg, {competitor_tier['good_engagement']:.1f}% is considered good",
                'Large accounts naturally have lower engagement rates',
                'Compare yourself to accounts in YOUR follower range instead'
            ]
        })
    
    # 2. Your Performance vs Your Tier Benchmark
    if user_avg_eng >= user_tier['good_engagement']:
        strategic_tips.append({
            'category': 'Your Performance',
            'priority': 'low',
            'icon': '🏆',
            'title': f'Excellent for {user_tier["name"]} Tier!',
            'description': f'Your engagement ({user_avg_eng:.2f}%) is above the "good" threshold ({user_tier["good_engagement"]}%) for accounts with {user_followers:,} followers.',
            'actions': [
                'Keep doing what you\'re doing!',
                'Focus on growing followers while maintaining engagement',
                'Document your successful content strategies'
            ]
        })
    elif user_avg_eng >= user_tier['avg_engagement']:
        strategic_tips.append({
            'category': 'Your Performance',
            'priority': 'medium',
            'icon': '📊',
            'title': f'Average for {user_tier["name"]} Tier',
            'description': f'Your engagement ({user_avg_eng:.2f}%) meets the average ({user_tier["avg_engagement"]}%) for your follower count.',
            'actions': [
                'Push for more interactive content to exceed average',
                'Study accounts in your tier with higher engagement',
                'Experiment with different content types'
            ]
        })
    elif user_avg_eng > 0:
        strategic_tips.append({
            'category': 'Your Performance',
            'priority': 'high',
            'icon': '📉',
            'title': f'Below Average for {user_tier["name"]} Tier',
            'description': f'Your engagement ({user_avg_eng:.2f}%) is below the average ({user_tier["avg_engagement"]}%) for accounts with {user_followers:,} followers.',
            'actions': [
                'Focus on quality over quantity',
                'Engage more with your existing audience',
                'Review your best performing posts and replicate',
                'Consider your posting times - are you reaching your audience?'
            ]
        })
    else:
        strategic_tips.append({
            'category': 'Your Performance',
            'priority': 'high',
            'icon': '📭',
            'title': 'No Post Data Available',
            'description': 'You have no posts synced yet. Add posts to get meaningful comparisons.',
            'actions': [
                'Start posting consistently',
                'Sync your account to fetch existing posts',
                'Aim for at least 3-5 posts per week'
            ]
        })
    
    # 3. Competitor Performance Analysis
    if avg_engagement_rate >= competitor_tier['good_engagement']:
        competitor_performance = 'excellent'
    elif avg_engagement_rate >= competitor_tier['avg_engagement']:
        competitor_performance = 'average'
    else:
        competitor_performance = 'below average'
    
    strategic_tips.append({
        'category': 'Competitor Insight',
        'priority': 'medium',
        'icon': '🔍',
        'title': f'Competitor is {competitor_performance.title()} for Their Tier',
        'description': f'@{username} ({followers:,} followers, {competitor_tier["name"]} tier) has {avg_engagement_rate:.2f}% engagement. Benchmark for their tier: {competitor_tier["avg_engagement"]:.1f}% avg.',
        'actions': [
            f'Their top content type: {top_content_type}' if top_content_type else 'Analyze their content strategy',
            f'They post {posting_frequency:.1f}x per week' if posting_frequency > 0 else 'Check their posting consistency',
            'Study what makes their content work (or not work)'
        ]
    })
    
    # 4. Posting Frequency Comparison (this is more directly comparable)
    if posting_frequency > 0:
        if user_posting_frequency < posting_frequency * 0.5:
            strategic_tips.append({
                'category': 'Consistency',
                'priority': 'high',
                'icon': '📅',
                'title': 'Post More Frequently',
                'description': f'They post {posting_frequency:.1f}x/week, you post {user_posting_frequency:.1f}x/week.',
                'actions': [
                    'Create a content calendar',
                    'Batch create content on weekends',
                    'Use scheduling tools'
                ]
            })
        elif user_posting_frequency > posting_frequency:
            strategic_tips.append({
                'category': 'Consistency',
                'priority': 'low',
                'icon': '✅',
                'title': 'Good Posting Frequency',
                'description': f'You post more frequently ({user_posting_frequency:.1f}x/week) than competitor ({posting_frequency:.1f}x/week).',
                'actions': [
                    'Maintain your consistency',
                    'Focus on content quality'
                ]
            })
    
    # 5. Growth Opportunity
    if followers > user_followers * 10:
        strategic_tips.append({
            'category': 'Growth',
            'priority': 'medium',
            'icon': '🚀',
            'title': 'Study Their Growth Strategy',
            'description': f'They have {followers/user_followers:.0f}x more followers. Learn from their journey.',
            'actions': [
                'Analyze their content themes and style',
                'Check their hashtag strategy',
                'Look for collaboration opportunities',
                'Study their bio and profile optimization'
            ]
        })
    
    # Build summary recommendation
    if tier_difference >= 2:
        recommendation = f"⚠️ Not directly comparable - {user_tier['name']} vs {competitor_tier['name']} tier. Compare with similar-sized accounts."
    elif user_avg_eng == 0:
        recommendation = "📭 Add posts to your account first to get meaningful comparisons."
    elif user_vs_benchmark >= 1:
        recommendation = f"✅ You're performing above average for your tier! Engagement: {user_avg_eng:.2f}% (benchmark: {user_tier['avg_engagement']}%)"
    else:
        recommendation = f"📈 Room to grow: Your {user_avg_eng:.2f}% engagement is below the {user_tier['avg_engagement']}% average for {user_tier['name']} tier."
    
    comparison = {
        'competitor': username,
        'competitor_followers': analysis.followers,
        'competitor_engagement': round(analysis.avg_engagement_rate, 2),
        'competitor_frequency': round(analysis.posting_frequency, 1),
        'competitor_top_content': analysis.top_content_type,
        'competitor_tier': competitor_tier['name'],
        'your_followers': user_followers,
        'your_engagement': round(user_avg_eng, 2),
        'your_frequency': round(user_posting_frequency, 1),
        'your_tier': user_tier['name'],
        'performance': performance,
        'recommendation': recommendation,
        'strategic_tips': strategic_tips,
        'is_real_data': is_real_data,
        'error_message': error_message
    }
    
    return comparison

def calculate_viral_score(post):
    score = 0
    
    if post.likes > 1000:
        score += 30
    elif post.likes > 500:
        score += 20
    elif post.likes > 100:
        score += 10
    
    if post.engagement_rate > 8:
        score += 25
    elif post.engagement_rate > 5:
        score += 15
    elif post.engagement_rate > 3:
        score += 10
    
    if post.shares > 100:
        score += 20
    elif post.shares > 50:
        score += 15
    elif post.shares > 20:
        score += 10
    
    if post.comments > 100:
        score += 15
    elif post.comments > 50:
        score += 10
    elif post.comments > 20:
        score += 5
    
    time_diff = timezone.now() - post.posted_at
    if time_diff.days < 1:
        score += 10
    
    return min(score, 100)
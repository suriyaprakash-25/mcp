"""
Real upload test script for YouTube Shorts and Instagram Reels.
Tests actual video upload to both platforms.
"""

import requests
import os
import json
from pathlib import Path

# Configuration
BASE_URL = "http://localhost:8000"
VIDEO_FILE = "WhatsApp Video 2025-08-12 at 00.35.59_aba0996f.mp4"

def test_server_health():
    """Test if server is running."""
    print("🔍 Checking server health...")
    try:
        response = requests.get(f"{BASE_URL}/health")
        if response.status_code == 200:
            print("✅ Server is healthy and running")
            print(f"   Response: {response.json()}")
            return True
        else:
            print(f"❌ Server health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Cannot connect to server: {e}")
        print("💡 Make sure the server is running: python main.py")
        return False

def test_youtube_upload():
    """Test YouTube Shorts upload with real video."""
    print("\n🎬 Testing YouTube Shorts Upload...")
    print("=" * 50)
    
    if not os.path.exists(VIDEO_FILE):
        print(f"❌ Video file not found: {VIDEO_FILE}")
        return False
    
    # Get video file size
    file_size = os.path.getsize(VIDEO_FILE)
    print(f"📁 Video file: {VIDEO_FILE}")
    print(f"📏 File size: {file_size / (1024*1024):.2f} MB")
    
    try:
        with open(VIDEO_FILE, 'rb') as video_file:
            files = {
                'file': (VIDEO_FILE, video_file, 'video/mp4')
            }
            data = {
                'title': 'Test Short from MCP Server',
                'description': 'This is a test video uploaded via the MCP server to YouTube Shorts. Testing the integration!',
                'tags': 'test,mcp,shorts,api,automation'
            }
            
            print("📤 Uploading to YouTube...")
            print(f"   Title: {data['title']}")
            print(f"   Description: {data['description'][:50]}...")
            print(f"   Tags: {data['tags']}")
            
            response = requests.post(
                f"{BASE_URL}/upload/youtube",
                files=files,
                data=data,
                timeout=120  # 2 minutes timeout for upload
            )
            
            print(f"\n📊 Response Status: {response.status_code}")
            
            try:
                result = response.json()
                print(f"📋 Response Data: {json.dumps(result, indent=2)}")
                
                if response.status_code == 200 and result.get('success'):
                    print("🎉 YouTube upload SUCCESSFUL!")
                    print(f"   Video ID: {result.get('video_id')}")
                    print(f"   Watch URL: {result.get('watch_url')}")
                    return True
                else:
                    print("⚠️  YouTube upload failed or returned error:")
                    error = result.get('error', 'Unknown error')
                    print(f"   Error: {error}")
                    
                    # Check for common issues
                    if 'invalid_scope' in error.lower():
                        print("💡 Fix: Update YouTube OAuth token with 'youtube.upload' scope")
                    elif 'quota' in error.lower():
                        print("💡 Fix: YouTube API quota exceeded, try again later")
                    elif 'authentication' in error.lower():
                        print("💡 Fix: Check YouTube API credentials in .env file")
                    
                    return False
                    
            except json.JSONDecodeError:
                print(f"❌ Invalid JSON response: {response.text}")
                return False
                
    except Exception as e:
        print(f"❌ YouTube upload error: {e}")
        return False

def test_instagram_upload():
    """Test Instagram Reels upload with real video."""
    print("\n📱 Testing Instagram Reels Upload...")
    print("=" * 50)
    
    if not os.path.exists(VIDEO_FILE):
        print(f"❌ Video file not found: {VIDEO_FILE}")
        return False
    
    # Get video file size
    file_size = os.path.getsize(VIDEO_FILE)
    print(f"📁 Video file: {VIDEO_FILE}")
    print(f"📏 File size: {file_size / (1024*1024):.2f} MB")
    
    try:
        with open(VIDEO_FILE, 'rb') as video_file:
            files = {
                'file': (VIDEO_FILE, video_file, 'video/mp4')
            }
            data = {
                'caption': 'Test Reel from MCP Server! 🚀\n\nTesting automated upload via API integration. #test #mcp #reels #automation #api'
            }
            
            print("📤 Uploading to Instagram...")
            print(f"   Caption: {data['caption'][:50]}...")
            
            response = requests.post(
                f"{BASE_URL}/upload/instagram",
                files=files,
                data=data,
                timeout=120  # 2 minutes timeout for upload
            )
            
            print(f"\n📊 Response Status: {response.status_code}")
            
            try:
                result = response.json()
                print(f"📋 Response Data: {json.dumps(result, indent=2)}")
                
                if response.status_code == 200 and result.get('success'):
                    print("🎉 Instagram upload SUCCESSFUL!")
                    print(f"   Reel ID: {result.get('reel_id')}")
                    print(f"   Permalink: {result.get('permalink')}")
                    return True
                else:
                    print("⚠️  Instagram upload failed or returned error:")
                    error = result.get('error', 'Unknown error')
                    print(f"   Error: {error}")
                    
                    # Check for common issues
                    if 'access token' in error.lower():
                        print("💡 Fix: Update Instagram access token in .env file")
                    elif 'permissions' in error.lower():
                        print("💡 Fix: Check Instagram API permissions")
                    elif 'business account' in error.lower():
                        print("💡 Fix: Ensure Instagram account is Business/Creator account")
                    elif 'file hosting' in error.lower():
                        print("💡 Fix: Configure file hosting (AWS S3, Cloudinary, etc.)")
                    
                    return False
                    
            except json.JSONDecodeError:
                print(f"❌ Invalid JSON response: {response.text}")
                return False
                
    except Exception as e:
        print(f"❌ Instagram upload error: {e}")
        return False

def main():
    """Run comprehensive upload tests."""
    print("🚀 REAL VIDEO UPLOAD TEST")
    print("=" * 60)
    print("Testing actual video upload to YouTube Shorts and Instagram Reels")
    print("=" * 60)
    
    # Check server health
    if not test_server_health():
        return
    
    # Test both platforms
    youtube_success = test_youtube_upload()
    instagram_success = test_instagram_upload()
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 UPLOAD TEST SUMMARY")
    print("=" * 60)
    print(f"🎬 YouTube Shorts:  {'✅ SUCCESS' if youtube_success else '❌ FAILED'}")
    print(f"📱 Instagram Reels: {'✅ SUCCESS' if instagram_success else '❌ FAILED'}")
    
    if youtube_success and instagram_success:
        print("\n🎉 ALL UPLOADS SUCCESSFUL!")
        print("Your video has been uploaded to both platforms!")
    elif youtube_success or instagram_success:
        print("\n⚠️  PARTIAL SUCCESS")
        print("One platform worked, check the other platform's credentials")
    else:
        print("\n❌ UPLOADS FAILED")
        print("Check API credentials and try again")
    
    print("\n💡 Next Steps:")
    if not youtube_success:
        print("   - Update YouTube OAuth token with proper scope")
    if not instagram_success:
        print("   - Update Instagram access token")
        print("   - Configure file hosting for Instagram")
    
    print(f"\n📺 Check your uploads:")
    print("   - YouTube: https://studio.youtube.com/")
    print("   - Instagram: https://www.instagram.com/")

if __name__ == "__main__":
    main()

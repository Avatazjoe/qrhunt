// lib/core/network/endpoints.dart
abstract class Endpoints {
  // Auth
  static const tokenObtain  = '/users/login/';
  static const tokenRefresh = '/users/token/refresh/';
  static const register     = '/users/register/';
  static const logout       = '/users/logout/';

  // Users
  static const me             = '/users/me/';
  static const updateProfile  = '/users/update_profile/';
  static const updateLocation = '/users/location/';
  static const onesignal      = '/users/onesignal/';
  static const leaderboard    = '/users/leaderboard/';

  // Anchors
  static const anchorsNearby = '/anchors/nearby/';
  static String anchorClaim(String id) => '/anchors/$id/claim/';
  static const myClaims = '/anchors/my-claims/';

  // Loyalty
  static const wallet      = '/loyalty/wallet/';
  static const stamps      = '/loyalty/stamps/';
  static const coupons     = '/loyalty/coupons/';
  static const redeemCoupon = '/loyalty/coupons/redeem/';
  static const cashback    = '/loyalty/cashback/';
  static const memberships = '/loyalty/memberships/';

  // Routes
  static const routes         = '/routes/';
  static const myRouteProgress = '/routes/my_progress/';
  static String completeCheckpoint(String routeId) => '/routes/$routeId/complete_checkpoint/';

  // Stories
  static const stories = '/stories/';

  // Quests
  static const quests = '/quests/';

  // Businesses
  static const businessesNearby = '/businesses/nearby/';

  // Notifications
  static const notifications = '/notifications/';
}

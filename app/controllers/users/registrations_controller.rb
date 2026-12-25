# frozen_string_literal: true

module Users
  # Handles account registration through Devise while keeping the shared Devise views.
  class RegistrationsController < Devise::RegistrationsController
    include Users::DeviseViews
    include MyPostsListing

    # Prepares the first page of the "my posts" tab for the my page.
    #
    # Runs after Devise's +authenticate_scope!+ (a prepended callback), so +current_user+ is present.
    before_action :load_my_posts, only: :edit # rubocop:disable Rails/LexicallyScopedActionFilter

    # Updates the account; loads the posts list only when the form is re-rendered after a failure.
    #
    # @return [void]
    def update
      super { |resource| load_my_posts if resource.errors.any? }
    end

    # Caps sign-ups per connection at 5 per hour (FR-010).
    #
    # Every submission counts, including ones that fail validation, so a bot cannot probe for free.
    # +prepend: true+ rejects the request before Devise builds the account, so nothing is created
    # (FR-012). Showing the form and changing or deleting an account are not limited.
    #
    # @return [void]
    rate_limit to: 5, within: 1.hour, only: :create, prepend: true,
               with: :render_too_many_requests

    protected

    # Requires the current password only when a new password or its confirmation is submitted.
    #
    # Blank password fields leave the password untouched, so the account is updated without
    # asking for (or checking) the current password.
    #
    # @param resource [User] the account being updated
    # @param params [ActionController::Parameters] the permitted account attributes
    # @return [Boolean] whether the account was updated
    def update_resource(resource, params)
      return super if params[:password].present? || params[:password_confirmation].present?

      resource.update_without_password(params.except(:current_password))
    end

    private

    # Assigns the first page of the signed-in user's posts.
    #
    # @return [void]
    def load_my_posts
      assign_my_posts(current_user)
    end
  end
end

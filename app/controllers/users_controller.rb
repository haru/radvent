# frozen_string_literal: true

# Manages users in the system.
#
# +show+ and +page+ make up the public author page listing a user's articles.
# Listing, editing info and deleting users are admin functions.
class UsersController < ApplicationController
  include LoadMorePage
  include ItemIdPaging

  before_action :admin_user!, only: %i[index edit_info update_info destroy]
  before_action :find_user, only: %i[show page edit_info update_info destroy]
  # After find_user so that a missing user answers 404 whatever the page number is.
  before_action :require_load_more_page, only: :page

  # Lists all users (admin view).
  #
  # @return [void]
  def index
    @menu = :users
    @users = User.all
    render layout: 'admin'
  end

  # Shows the author page: the user's articles that the viewer may read, newest first (page 1). Open to
  # guests.
  #
  # @return [void]
  def show
    @page = 1
    assign_author_items
  end

  # Returns page 2 and above of the author page as a Turbo Frame fragment. Open to guests.
  #
  # @return [void]
  def page
    assign_author_items
    render layout: false
  end

  # Displays a form to edit user info (admin view).
  #
  # @return [void]
  def edit_info
    @menu = :users
    render layout: 'admin'
  end

  # Updates user info (email, name, admin flag).
  #
  # On success redirects to the edit screen with a success notice;
  # on failure re-renders the edit form in the admin layout with 422.
  #
  # @return [void]
  def update_info
    @user.attributes = params.expect(user: %i[email name admin])
    if @user.save
      redirect_to edit_user_path(@user), status: :see_other, notice: t('users.updated')
    else
      @menu = :users
      render :edit_info, layout: 'admin', status: :unprocessable_content
    end
  end

  # Deletes a user.
  #
  # @return [void]
  def destroy
    @user.destroy!
    redirect_to users_path, status: :see_other
  end

  private

  # Loads the articles of the current page of the author page.
  #
  # @return [void]
  def assign_author_items
    @author_items, @author_next_page = load_item_page(Item.authored_readable(@user, current_user), @page)
  end

  def find_user
    @user = User.find_by(id: params.expect(:id))
    render_not_found unless @user
  end
end

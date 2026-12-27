require "open3"
require "json"

module ImageWebpPath
  def image_webp_path(path)
    path = path.to_s
    return path unless path.start_with?("/assets/images/")

    path.sub(/\.(png|jpe?g)\z/i, ".webp")
  end
end

Liquid::Template.register_filter(ImageWebpPath)

module ImageBuild
  def self.run(site, *args)
    script = File.join(site.source, "_scripts", "convert_images.py")
    output, status = Open3.capture2e("python3", script, File.join(site.source, "assets", "images"), *args)
    raise Jekyll::Errors::FatalException, "WebP processing failed:\n#{output}" unless status.success?

    output
  end
end

Jekyll::Hooks.register :site, :pre_render do |site|
  site.data["responsive_images"] = JSON.parse(ImageBuild.run(site, "--manifest"))
end

Jekyll::Hooks.register :site, :post_write do |site|
  output = ImageBuild.run(site, File.join(site.dest, "assets", "images"),
    File.join(site.dest, "assets", "responsive-images"))
  Jekyll.logger.info "Images:", output.strip unless output.strip.empty?
end

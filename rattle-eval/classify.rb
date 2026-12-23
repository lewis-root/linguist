#!/usr/bin/env ruby
# Classify every corpus file with the Linguist checkout passed via -I and write a TSV.
require "linguist"

manifest = ARGV[0] or abort "usage: classify.rb MANIFEST OUT.tsv"
out = ARGV[1] or abort "usage: classify.rb MANIFEST OUT.tsv"

File.open(out, "w") do |io|
  io.puts "id\tclass\tsplit\tactual\tsource"
  File.foreach(manifest).with_index do |line, index|
    next if index.zero?
    id, cls, split, source, _original, corpus = line.chomp.split("\t")
    data = File.binread(corpus)
    actual = Linguist::Blob.new(corpus, data).language&.name || "nil"
    io.puts [id, cls, split, actual, source].join("\t")
  end
end

//! `pixoo` — an unofficial CLI and MCP server for the Divoom Pixoo 64.

mod account;
mod app;
mod cli;
mod community;
mod config;
mod custom;
mod device;
mod faces;
mod gallery;
mod guide;
mod live;
mod mcp;
mod observe;
mod playlists;
mod published_designs;
mod publishing;
mod render;
mod rewards;
mod secrets;
mod social;
mod sound;
mod state;
mod video;

use clap::Parser;
use pk_cli_core::output;

fn main() {
    let cli = cli::Cli::parse();
    if let Err(e) = cli::run(&cli) {
        std::process::exit(output::fail(&e, cli.common.json));
    }
}
